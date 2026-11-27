import csv
import json
import sys
from pathlib import Path

import requests
from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parent))

from collect_data import find_listings, extract_record, FIELDS

URL = "https://www.property.co.zw/houses-for-sale/kwekwe"
OUTPUT = Path("data/raw/kwekwe_candidates.csv")
MAIN_FILE = Path("data/raw/houses_raw.csv")

HEADERS = {
    "User-Agent": "AcademicResearchHousePriceProject/1.0"
}

EXPECTED_NEW_IDS = {
    "DBT255915",
    "SYR259013",
}


def load_json_ld(soup):
    objects = []

    for script in soup.find_all(
        "script", type="application/ld+json"
    ):
        raw = script.string or script.get_text(strip=True)

        if not raw:
            continue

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
    print("Starting Kwekwe collection...")

    import pandas as pd

    main_df = pd.read_csv(MAIN_FILE, dtype=str)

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

    print(
        "TITLE:",
        soup.title.get_text(strip=True) if soup.title else "No title"
    )

    listings = []

    for obj in load_json_ld(soup):
        listings.extend(find_listings(obj))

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

    found_ids = {
        str(record["listing_id"]).strip()
        for record in new_records
    }

    print(
        "ALREADY IN MAIN DATASET:",
        len(existing_ids.intersection(records_by_id))
    )
    print("POTENTIALLY NEW RECORDS:", len(new_records))
    print("NEW IDS FOUND:", sorted(found_ids))

    if found_ids != EXPECTED_NEW_IDS:
        print("\nWARNING: IDs differ from the initial audit.")
        print("Expected:", sorted(EXPECTED_NEW_IDS))
        print("Found:", sorted(found_ids))

    for record in new_records:
        record["city"] = "Kwekwe"

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(new_records)

    print("\nKWEKWE COLLECTION COMPLETE")
    print("Candidate records:", len(new_records))
    print("Output file:", OUTPUT)
    print("Main dataset unchanged:", MAIN_FILE)


if __name__ == "__main__":
    main()
