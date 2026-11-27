import csv
import json
import sys
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

# Import the existing project collection functions
sys.path.insert(0, str(Path(__file__).resolve().parent))

from collect_data import find_listings, extract_record, FIELDS

URL = "https://www.property.co.zw/houses-for-sale/masvingo"
OUTPUT = Path("data/raw/masvingo_candidates.csv")
MAIN_FILE = Path("data/raw/houses_raw.csv")

HEADERS = {
    "User-Agent": "AcademicResearchHousePriceProject/1.0"
}

EXPECTED_NEW_IDS = {
    "CPC260193",
    "GZR260176",
    "HFP260213",
    "SYR250562",
    "ZMR260181",
}


def load_json_ld(soup):
    """Extract JSON-LD objects from the page."""
    objects = []

    for script in soup.find_all(
        "script", type="application/ld+json"
    ):
        if not script.string and not script.get_text(strip=True):
            continue

        raw = script.string or script.get_text(strip=True)

        try:
            data = json.loads(raw)
            if isinstance(data, list):
                objects.extend(data)
            else:
                objects.append(data)
        except json.JSONDecodeError:
            continue

    return objects


def main():
    print("Starting Masvingo collection...")

    main_df = __import__("pandas").read_csv(
        MAIN_FILE, dtype=str
    )

    existing_ids = set(
        main_df["listing_id"].dropna().str.strip()
    )

    response = requests.get(
        URL,
        headers=HEADERS,
        timeout=30
    )

    print("HTTP STATUS:", response.status_code)
    print("FINAL URL:", response.url)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    print("TITLE:", soup.title.get_text(strip=True) if soup.title else "No title")

    json_objects = load_json_ld(soup)
    listings = []

    for obj in json_objects:
        listings.extend(find_listings(obj))

    # Deduplicate structured listings by listing ID
    records_by_id = {}

    for item in listings:
        record = extract_record(item)
        listing_id = str(record.get("listing_id") or "").strip()

        if listing_id:
            records_by_id[listing_id] = record

    print("STRUCTURED LISTINGS:", len(listings))
    print("UNIQUE LISTING IDs:", len(records_by_id))

    new_records = [
        record
        for listing_id, record in records_by_id.items()
        if listing_id not in existing_ids
    ]

    print("ALREADY IN MAIN DATASET:", len(existing_ids.intersection(records_by_id)))
    print("POTENTIALLY NEW RECORDS:", len(new_records))

    found_ids = {
        str(record.get("listing_id")).strip()
        for record in new_records
    }

    print("NEW IDS FOUND:", sorted(found_ids))

    # Do not silently accept an unexpected collection result.
    if found_ids != EXPECTED_NEW_IDS:
        print("\nWARNING: New IDs differ from the initial audit.")
        print("Expected:", sorted(EXPECTED_NEW_IDS))
        print("Found:", sorted(found_ids))
        print("Review the candidate file carefully before merging.")

    # Assign city because the structured data may leave it blank.
    for record in new_records:
        record["city"] = "Masvingo"

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    # Write candidates only; the main dataset is not modified.
    with OUTPUT.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(new_records)

    print("\nMASVINGO COLLECTION COMPLETE")
    print("Candidate records:", len(new_records))
    print("Output file:", OUTPUT)
    print("Main dataset unchanged:", MAIN_FILE)

    time.sleep(2)


if __name__ == "__main__":
    main()
