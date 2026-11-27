import csv
import json
import time
import requests
import pandas as pd

from pathlib import Path
from bs4 import BeautifulSoup
from collect_data import find_listings, extract_record, FIELDS

BASE_URL = "https://www.property.co.zw/houses-for-sale/gweru"
HEADERS = {"User-Agent": "AcademicResearchHousePriceProject/1.0"}

MAIN_FILE = Path("data/raw/houses_raw.csv")
OUTPUT_FILE = Path("data/raw/gweru_candidates.csv")

EXCLUDE_IDS = {"TST217579"}

EXPECTED_IDS = {
    "EEL229642",
    "SBRE258442",
    "EEL236240",
    "EEL139966",
    "EEL255787",
    "EEL227180",
    "PRCL254649",
    "SYR256721",
    "EEL250431",
}

main = pd.read_csv(MAIN_FILE, dtype=str)
existing_ids = set(main["listing_id"].dropna().str.strip())

records = {}

for page in [1, 2]:
    url = BASE_URL if page == 1 else f"{BASE_URL}?page={page}"

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=30
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    page_listings = []

    for script in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(script.string or script.get_text())
            page_listings.extend(find_listings(data))
        except (json.JSONDecodeError, TypeError):
            continue

    for item in page_listings:
        record = extract_record(item)
        listing_id = str(record.get("listing_id", "")).strip()

        if listing_id in EXPECTED_IDS and listing_id not in existing_ids:
            records[listing_id] = record

    print(f"Page {page}: {len(page_listings)} structured listings")
    time.sleep(2)

missing = EXPECTED_IDS - set(records)

if missing:
    raise SystemExit(
        f"STOP: These expected listings were not collected: {sorted(missing)}"
    )

candidate_list = list(records.values())

if len(candidate_list) != 9:
    raise SystemExit(
        f"STOP: Expected 9 candidates, found {len(candidate_list)}"
    )

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=FIELDS)
    writer.writeheader()
    writer.writerows(candidate_list)

print("\nGWERU COLLECTION COMPLETE")
print("Candidates collected:", len(candidate_list))
print("Excluded test listing:", "TST217579")
print("Output:", OUTPUT_FILE)

for record in candidate_list:
    print(
        record["listing_id"], "|",
        record["title"], "|",
        record["price"], record["currency"],
        "|", record["suburb"]
    )
