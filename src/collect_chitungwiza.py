import csv
import json
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parent))
from collect_data import find_listings, extract_record, FIELDS

BASE_URL = "https://www.property.co.zw/houses-for-sale/chitungwiza"
MAIN = Path("data/raw/houses_raw.csv")
OUTPUT = Path("data/raw/chitungwiza_candidates.csv")

HEADERS = {
    "User-Agent": "AcademicResearchHousePriceProject/1.0"
}


def recover_listing_id(record):
    listing_id = str(record.get("listing_id") or "").strip()

    if re.fullmatch(r"[A-Z]{2,5}\d{6}", listing_id):
        return listing_id

    url = str(record.get("listing_url") or "")
    match = re.search(
        r"/houses-([A-Z]{2,5}\d{6})(?:[/?#]|$)",
        url,
        re.IGNORECASE
    )

    return match.group(1).upper() if match else ""


def main():
    existing = set(
        pd.read_csv(MAIN, dtype=str)["listing_id"]
        .dropna()
        .str.strip()
    )

    records = {}

    for page in range(1, 6):
        print(f"\nCollecting Chitungwiza page {page}...")

        response = requests.get(
            f"{BASE_URL}?page={page}",
            headers=HEADERS,
            timeout=30
        )

        print("HTTP STATUS:", response.status_code)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        for script in soup.find_all(
            "script", type="application/ld+json"
        ):
            raw = script.string or script.get_text(strip=True)

            try:
                data = json.loads(raw)
            except (json.JSONDecodeError, TypeError):
                continue

            for item in find_listings(data):
                record = extract_record(item)
                listing_id = recover_listing_id(record)

                if listing_id and listing_id not in existing:
                    record["listing_id"] = listing_id
                    record["city"] = "Chitungwiza"
                    records[listing_id] = record

        time.sleep(2)

    print("\nNEW UNIQUE IDS:", sorted(records))
    print("NEW RECORD COUNT:", len(records))

    if not records:
        print("No new candidates found.")
        print("Main dataset unchanged.")
        return

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(records.values())

    print("\nCHITUNGWIZA COLLECTION COMPLETE")
    print("Candidate records:", len(records))
    print("Output:", OUTPUT)
    print("Main dataset unchanged.")


if __name__ == "__main__":
    main()
