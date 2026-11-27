import csv
import json
import sys
import time
from pathlib import Path
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

# Reuse the existing project's extraction functions and field definitions.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from collect_data import find_listings, extract_record, FIELDS

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data" / "raw"

SOURCE_URL = (
    "https://www.property.co.zw/"
    "houses-for-sale/harare-north"
)

EXISTING_CSV = DATA_DIR / "houses_raw.csv"
OUTPUT_CSV = DATA_DIR / "harare_north_candidates.csv"

HEADERS = {
    "User-Agent": "AcademicResearchHousePriceProject/1.0"
}

PAGE_DELAY = 2
MAX_PAGES = 50


def load_existing_ids():
    existing = set()

    if EXISTING_CSV.exists():
        with EXISTING_CSV.open(
            newline="", encoding="utf-8"
        ) as file:
            for row in csv.DictReader(file):
                listing_id = row.get("listing_id", "").strip()
                if listing_id:
                    existing.add(listing_id)

    return existing


def get_page_records(soup):
    items = []

    for script in soup.find_all(
        "script", type="application/ld+json"
    ):
        try:
            data = json.loads(
                script.string or script.get_text()
            )
            items.extend(find_listings(data))
        except (json.JSONDecodeError, TypeError):
            continue

    return items


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    existing_ids = load_existing_ids()
    collected = {}

    total_encounters = 0
    duplicate_encounters = 0
    empty_pages = 0

    session = requests.Session()
    session.headers.update(HEADERS)

    print("Existing dataset IDs:", len(existing_ids))
    print("Starting Harare North collection...")

    for page in range(1, MAX_PAGES + 1):
        url = (
            SOURCE_URL
            if page == 1
            else f"{SOURCE_URL}?page={page}"
        )

        print(f"\nRequesting page {page}: {url}")

        try:
            response = session.get(url, timeout=90)
            response.raise_for_status()
        except requests.RequestException as error:
            print("Request failed:", error)
            break

        soup = BeautifulSoup(response.text, "lxml")
        items = get_page_records(soup)

        page_new = 0

        for item in items:
            # Handle identifiers represented as PropertyValue objects.
            item = dict(item)
            identifier = item.get("identifier")

            if isinstance(identifier, dict):
                item["identifier"] = identifier.get("value")

            record = extract_record(item)

            if not record:
                continue

            listing_id = str(record["listing_id"]).strip()
            record["listing_id"] = listing_id

            if not listing_id:
                continue

            total_encounters += 1

            if listing_id in collected:
                duplicate_encounters += 1
                continue

            if listing_id in existing_ids:
                continue

            collected[listing_id] = record
            page_new += 1

        print("Structured listings:", len(items))
        print("New candidate records:", page_new)
        print("Total new candidates:", len(collected))

        if not items:
            empty_pages += 1
        else:
            empty_pages = 0

        if empty_pages >= 2:
            print("Two empty pages encountered. Stopping.")
            break

        if page < MAX_PAGES:
            time.sleep(PAGE_DELAY)

    candidates = list(collected.values())

    # Save only to a separate CSV. Never overwrite houses_raw.csv.
    with OUTPUT_CSV.open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(candidates)

    print("\n" + "=" * 50)
    print("HARARE NORTH COLLECTION COMPLETE")
    print("=" * 50)
    print("Existing unique IDs:", len(existing_ids))
    print("Unique new candidates:", len(candidates))
    print("Repeated candidate encounters:", duplicate_encounters)
    print("Output CSV:", OUTPUT_CSV)
    print("Collection date:", datetime.now(timezone.utc).isoformat())
    print("Main dataset changed: NO")
    print("=" * 50)


if __name__ == "__main__":
    main()
