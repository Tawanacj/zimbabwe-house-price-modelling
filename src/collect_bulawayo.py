import sys
import json
import csv
import time
import requests
import pandas as pd

from pathlib import Path
from bs4 import BeautifulSoup

sys.path.insert(0, "src")
from collect_data import find_listings, extract_record, FIELDS

BASE_URL = "https://www.property.co.zw/houses-for-sale/bulawayo"
MAIN_CSV = Path("data/raw/houses_raw.csv")
OUTPUT_CSV = Path("data/raw/bulawayo_candidates.csv")

if OUTPUT_CSV.exists():
    raise SystemExit(
        f"STOP: {OUTPUT_CSV} already exists. "
        "No file has been overwritten."
    )

main = pd.read_csv(MAIN_CSV, dtype=str)
existing_ids = set(main["listing_id"].dropna().str.strip())
existing_ids.discard("")

# New IDs already identified in Harare South, East and West.
other_area_ids = {
    "TPR260198",
    "DRF255617",
    "GAT260200",
    "GDW189665",
    "JSPP223091",
    "RWS260267",
    "SYR260187",
    "TWP260217",
}

session = requests.Session()
session.headers.update({
    "User-Agent": "AcademicResearchHousePriceProject/1.0"
})

records = {}

for page in range(1, 16):
    url = BASE_URL if page == 1 else f"{BASE_URL}?page={page}"

    response = session.get(url, timeout=30)
    print(f"Page {page}: HTTP {response.status_code}")

    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or script.get_text())
        except (json.JSONDecodeError, TypeError):
            continue

        for item in find_listings(data):
            listing_id = item.get("identifier")

            if isinstance(listing_id, dict):
                listing_id = listing_id.get("value")

            if not listing_id:
                continue

            listing_id = str(listing_id).strip()

            if not listing_id:
                continue

            if listing_id in existing_ids or listing_id in other_area_ids:
                continue

            if listing_id in records:
                continue

            item = dict(item)
            item["identifier"] = listing_id

            record = extract_record(item)
            record["listing_id"] = listing_id

            records[listing_id] = record

    time.sleep(2)

with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=FIELDS)
    writer.writeheader()
    writer.writerows(records.values())

candidate_df = pd.read_csv(OUTPUT_CSV, dtype=str)

print("\n" + "=" * 50)
print("BULAWAYO COLLECTION COMPLETE")
print("=" * 50)
print("Candidate records:", len(candidate_df))
print("Unique listing IDs:", candidate_df["listing_id"].nunique())
print("Missing listing IDs:", candidate_df["listing_id"].isna().sum())
print("Missing prices:", candidate_df["price"].isna().sum())
print("Missing descriptions:", candidate_df["description"].isna().sum())
print("Missing image URLs:", candidate_df["image_urls"].isna().sum())
print("Output:", OUTPUT_CSV)
print("Main dataset changed: NO")
