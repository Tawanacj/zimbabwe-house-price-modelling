import argparse
import csv
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse
import xml.etree.ElementTree as ET

import pandas as pd
import requests
from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parent))
from collect_data import find_listings, extract_record, FIELDS

BASE = "https://www.property.co.zw"
ROOT = BASE + "/houses-for-sale"
MAIN = Path("data/raw/houses_raw.csv")
AUDIT = Path("data/raw/nationwide_audit.csv")
ACCEPTED = Path("data/raw/nationwide_accepted.csv")
REVIEW = Path("data/raw/nationwide_review.csv")

HEADERS = {
    "User-Agent": "AcademicResearchHousePriceProject/1.0"
}
DELAY = 2
MAX_PAGES_PER_LOCATION = 50

ID_PATTERN = re.compile(r"[A-Z]{2,5}\d{6}", re.I)

POSITIVE_TITLE = re.compile(
    r"\b(house|home|townhouse|cottage|bungalow|villa|"
    r"cluster|mansion|farmhouse|duplex)\b",
    re.I
)

NEGATIVE_TITLE = re.compile(
    r"\b(apartment|flat|vacant stand|residential stand|"
    r"commercial|office|shop|warehouse|industrial|"
    r"vacant land|plot for sale|land for sale)\b",
    re.I
)


def clean_text(value):
    if value is None:
        return ""
    return str(value).strip()


def recover_id(record):
    value = clean_text(record.get("listing_id"))

    match = ID_PATTERN.search(value)
    if match:
        return match.group(0).upper()

    url = clean_text(record.get("listing_url"))
    match = ID_PATTERN.search(url)

    return match.group(0).upper() if match else ""


def location_name(slug):
    return " ".join(
        word.capitalize() for word in slug.replace("-", " ").split()
    )


def discover_locations(session):
    """Discover geographic house-for-sale pages, excluding feature filters."""
    locations = {}

    excluded_slugs = {
        "borehole", "furnished", "swimming-pool", "regional"
    }

    print("\\nDISCOVERING GEOGRAPHIC PROPERTY LOCATIONS")

    try:
        response = session.get(ROOT, timeout=40)
        print("Main category HTTP STATUS:", response.status_code)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        for link in soup.find_all("a", href=True):
            absolute = urljoin(BASE, link["href"])
            parsed = urlparse(absolute)

            match = re.fullmatch(
                r"/houses-for-sale/([a-z0-9-]+)/?",
                parsed.path,
                re.I
            )

            if match:
                slug = match.group(1).lower()

                if slug in excluded_slugs:
                    continue

                if re.fullmatch(r"\d+-bedroom", slug):
                    continue

                locations[slug] = BASE + parsed.path.rstrip("/")

    except Exception as exc:
        print("Main category discovery warning:", exc)

    sitemap_urls = [
        BASE + "/sitemap.xml",
        BASE + "/sitemap_index.xml"
    ]

    for sitemap_url in sitemap_urls:
        try:
            response = session.get(sitemap_url, timeout=30)

            if response.status_code != 200:
                continue

            root = ET.fromstring(response.content)

            for element in root.iter():
                if not element.tag.lower().endswith("loc"):
                    continue

                url = clean_text(element.text)
                parsed = urlparse(url)

                match = re.fullmatch(
                    r"/houses-for-sale/([a-z0-9-]+)/?",
                    parsed.path,
                    re.I
                )

                if match:
                    slug = match.group(1).lower()

                    if slug in excluded_slugs:
                        continue

                    if re.fullmatch(r"\d+-bedroom", slug):
                        continue

                    locations[slug] = BASE + parsed.path.rstrip("/")

            time.sleep(1)

        except Exception as exc:
            print("Sitemap discovery warning:", exc)

    print("Geographic pages discovered:", len(locations))

    for slug in sorted(locations):
        print(" -", location_name(slug), locations[slug])

    return locations


def extract_page(session, url, location=None):
    response = session.get(url, timeout=40)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    records = []

    for script in soup.find_all(
        "script", type="application/ld+json"
    ):
        raw = script.string or script.get_text(strip=True)

        try:
            data = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            continue

        for item in find_listings(data):
            try:
                record = extract_record(item)
            except Exception as exc:
                print("Record extraction warning:", exc)
                continue

            if not isinstance(record, dict):
                print("Record extraction warning: invalid record; skipping.")
                continue

            listing_id = recover_id(record)

            if listing_id:
                record["listing_id"] = listing_id

            if location and not clean_text(record.get("city")):
                record["city"] = location

            records.append(record)

    return records


def classify(record):
    title = clean_text(record.get("title"))
    description = clean_text(record.get("description"))

    if NEGATIVE_TITLE.search(title):
        return "excluded", "Title indicates non-house property"

    if not POSITIVE_TITLE.search(title):
        # Do not automatically accept unclear property types.
        return "review", "Title does not clearly identify a house"

    price = pd.to_numeric(record.get("price"), errors="coerce")
    currency = clean_text(record.get("currency"))

    if pd.isna(price) or price <= 0:
        return "review", "Missing or invalid asking price"

    if not currency:
        return "review", "Missing price currency"

    if not clean_text(record.get("listing_id")):
        return "review", "Missing listing ID"

    if not description:
        return "review", "Missing description"

    return "accepted", "Unique priced residential house listing"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Collect and audit without merging into the main dataset"
    )
    args = parser.parse_args()

    if not MAIN.exists():
        raise FileNotFoundError(f"Main dataset not found: {MAIN}")

    main_df = pd.read_csv(MAIN, dtype={"listing_id": str})

    if "listing_id" not in main_df.columns:
        raise ValueError("Main dataset has no listing_id column.")

    existing_ids = set(
        main_df["listing_id"].dropna().str.strip()
    )

    print("=" * 65)
    print("NATIONWIDE HOUSE COLLECTION")
    print("=" * 65)
    print("Existing main dataset:", len(main_df))
    print("Existing unique IDs:", len(existing_ids))
    print("Mode:", "DRY RUN" if args.dry_run else "COLLECT AND MERGE")

    session = requests.Session()
    session.headers.update(HEADERS)

    locations = discover_locations(session)

    # Also scan the national houses-for-sale category.
    sources = [("Zimbabwe", ROOT)]

    for slug, url in sorted(locations.items()):
        sources.append((location_name(slug), url))

    all_records = []
    fetched_ids = set()
    pages_scanned = 0

    for location, base_url in sources:
        print(f"\n{'=' * 55}")
        print("SCANNING:", location)
        print(base_url)

        seen_page_signatures = set()

        for page in range(1, MAX_PAGES_PER_LOCATION + 1):
            if page == 1:
                page_url = base_url
            else:
                page_url = f"{base_url}?page={page}"

            print(f"Page {page}...", end=" ")

            try:
                records = extract_page(
                    session,
                    page_url,
                    None if location == "Zimbabwe" else location
                )
                pages_scanned += 1
                print("Listings:", len(records))

            except requests.RequestException as exc:
                print("REQUEST ERROR:", exc)
                break

            if not records:
                print("No listings returned; stopping this location.")
                break

            page_keys = set()

            for record in records:
                listing_id = recover_id(record)
                if listing_id:
                    record["listing_id"] = listing_id

                key = listing_id or clean_text(record.get("listing_url"))

                if key:
                    page_keys.add(key)

            # Stop only if the entire page is an exact repeat.
            signature = frozenset(page_keys)

            if signature and signature in seen_page_signatures:
                print("Exact repeated page detected; stopping this location.")
                break

            if signature:
                seen_page_signatures.add(signature)

            for record in records:
                listing_id = recover_id(record)
                if listing_id:
                    record["listing_id"] = listing_id

                key = listing_id or clean_text(record.get("listing_url"))

                if not key:
                    key = f"unknown-{len(all_records)}"

                if key in fetched_ids:
                    continue

                fetched_ids.add(key)
                record["_source_location"] = location
                record["_source_url"] = page_url
                all_records.append(record)

            time.sleep(DELAY)

    print("\n" + "=" * 65)
    print("COLLECTION FINISHED")
    print("=" * 65)
    print("Locations scanned:", len(sources))
    print("Pages scanned:", pages_scanned)
    print("Unique collected records:", len(all_records))

    # Audit and remove IDs already in the main dataset.
    audit_rows = []
    accepted_records = []
    review_records = []
    candidate_ids = set()

    for record in all_records:
        listing_id = clean_text(record.get("listing_id"))

        if listing_id and listing_id in existing_ids:
            status = "already_exists"
            reason = "Listing ID already in main dataset"

        elif listing_id and listing_id in candidate_ids:
            status = "duplicate_candidate"
            reason = "Repeated listing ID during nationwide scan"

        else:
            status, reason = classify(record)

        if status == "accepted":
            candidate_ids.add(listing_id)
            accepted_records.append(record)

        elif status == "review":
            review_records.append(record)

        audit_record = {
            key: record.get(key, "")
            for key in FIELDS
        }
        audit_record["source_location"] = record.get(
            "_source_location", ""
        )
        audit_record["source_page"] = record.get(
            "_source_url", ""
        )
        audit_record["audit_status"] = status
        audit_record["audit_reason"] = reason
        audit_rows.append(audit_record)

    audit_columns = (
        FIELDS
        + ["source_location", "source_page",
           "audit_status", "audit_reason"]
    )

    pd.DataFrame(
        audit_rows, columns=audit_columns
    ).to_csv(AUDIT, index=False)

    pd.DataFrame(
        accepted_records, columns=FIELDS
    ).to_csv(ACCEPTED, index=False)

    pd.DataFrame(
        review_records, columns=FIELDS
    ).to_csv(REVIEW, index=False)

    print("\nNATIONWIDE AUDIT RESULTS")
    print("Already in main dataset:", sum(
        r["audit_status"] == "already_exists" for r in audit_rows
    ))
    print("Duplicate candidates:", sum(
        r["audit_status"] == "duplicate_candidate" for r in audit_rows
    ))
    print("Rejected non-house listings:", sum(
        r["audit_status"] == "excluded" for r in audit_rows
    ))
    print("Needs manual review:", len(review_records))
    print("Approved unique houses:", len(accepted_records))

    print("\nAudit file:", AUDIT)
    print("Approved candidates:", ACCEPTED)
    print("Manual review file:", REVIEW)

    if args.dry_run:
        print("\nDRY RUN: Main dataset was not changed.")
        return

    if not accepted_records:
        print("\nNo approved new houses to merge.")
        print("Main dataset unchanged.")
        return

    new_df = pd.DataFrame(accepted_records, columns=FIELDS)

    # Align candidate columns with the main dataset.
    for col in main_df.columns:
        if col not in new_df.columns:
            new_df[col] = pd.NA

    new_df = new_df.reindex(columns=main_df.columns)

    combined = pd.concat(
        [main_df, new_df],
        ignore_index=True
    )

    combined["listing_id"] = (
        combined["listing_id"].astype("string").str.strip()
    )

    if combined["listing_id"].isna().any():
        raise ValueError("Missing IDs detected. Merge cancelled.")

    if combined["listing_id"].duplicated().any():
        raise ValueError("Duplicate IDs detected. Merge cancelled.")

    backup = MAIN.with_name(
        "houses_raw_backup_before_nationwide_"
        + datetime.now().strftime("%Y%m%d_%H%M%S")
        + ".csv"
    )

    temporary = MAIN.with_name("houses_raw_nationwide_temp.csv")

    main_df.to_csv(backup, index=False)
    combined.to_csv(temporary, index=False)
    temporary.replace(MAIN)

    print("\n" + "=" * 65)
    print("NATIONWIDE MERGE SUCCESSFUL")
    print("=" * 65)
    print("Backup:", backup)
    print("Original rows:", len(main_df))
    print("New houses added:", len(new_df))
    print("Combined rows:", len(combined))
    print("Unique IDs:", combined["listing_id"].nunique())
    print("Missing IDs:", combined["listing_id"].isna().sum())
    print("Duplicate IDs:", combined["listing_id"].duplicated().sum())
    print("Remaining to 2,500:", max(0, 2500 - len(combined)))
    print("\nExisting image files were not changed.")
    print("New images have not yet been downloaded.")


if __name__ == "__main__":
    main()
