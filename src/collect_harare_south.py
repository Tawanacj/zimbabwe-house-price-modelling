import csv
import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parent))
from collect_data import find_listings, extract_record, FIELDS

BASE_URL = "https://www.property.co.zw/houses-for-sale/harare-south"
MAIN = Path("data/raw/houses_raw.csv")
OUTPUT = Path("data/raw/harare_south_candidates.csv")

EXPECTED = {"GAT260315", "HVN259557"}
HEADERS = {"User-Agent": "AcademicResearchHousePriceProject/1.0"}


def main():
    existing = set(
        pd.read_csv(MAIN, dtype=str)["listing_id"].dropna().str.strip()
    )

    records = {}

    for page in range(1, 6):
        url = f"{BASE_URL}?page={page}"
        print(f"Collecting page {page}...")

        response = requests.get(url, headers=HEADERS, timeout=30)
        print("HTTP:", response.status_code)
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
                listing_id = str(
                    record.get("listing_id") or ""
                ).strip()

                if listing_id and listing_id not in existing:
                    record["city"] = "Harare"
                    records[listing_id] = record

        time.sleep(2)

    found = set(records)

    print("\nNEW UNIQUE IDS:", sorted(found))

    if found != EXPECTED:
        raise SystemExit(
            f"STOP: Expected {sorted(EXPECTED)}, "
            f"found {sorted(found)}. Main dataset unchanged."
        )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(records.values())

    print("\nHARARE SOUTH COLLECTION COMPLETE")
    print("Candidate rows:", len(records))
    print("Candidate IDs:", sorted(records))
    print("Output:", OUTPUT)
    print("Main dataset unchanged.")


if __name__ == "__main__":
    main()
