import csv
import json
import requests
from bs4 import BeautifulSoup
from pathlib import Path

from collect_data import find_listings, extract_record, FIELDS

URL = "https://www.property.co.zw/houses-for-sale/mutare"
TARGET_ID = "GAT254609"
OUTPUT = Path("data/raw/mutare_candidates.csv")

response = requests.get(
    URL,
    headers={"User-Agent": "AcademicResearchHousePriceProject/1.0"},
    timeout=30
)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

all_listings = []

# Parse JSON-LD into Python dictionaries before searching.
for script in soup.select('script[type="application/ld+json"]'):
    try:
        data = json.loads(script.string or script.get_text())
        all_listings.extend(find_listings(data))
    except (json.JSONDecodeError, TypeError):
        continue

print("STRUCTURED LISTINGS FOUND:", len(all_listings))

records = []

for item in all_listings:
    record = extract_record(item)

    if str(record.get("listing_id", "")).strip() == TARGET_ID:
        records.append(record)

if len(records) != 1:
    raise SystemExit(
        f"Expected exactly 1 record for {TARGET_ID}, found {len(records)}. "
        "Main dataset unchanged."
    )

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

with OUTPUT.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=FIELDS)
    writer.writeheader()
    writer.writerows(records)

record = records[0]

print("\nMUTARE COLLECTION SUCCESSFUL")
print("Records extracted:", len(records))
print("Output:", OUTPUT)
print("ID:", record["listing_id"])
print("Title:", record["title"])
print("Price:", record["price"], record["currency"])
print("Suburb:", record["suburb"])
print("Region:", record["region"])
print("Bedrooms:", record["bedrooms"])
print("Land size field:", record["land_size"])
print("Floor size:", record["floor_size"])
print("Description length:", len(record["description"] or ""))
print("Image URLs:", len(record["image_urls"] or ""))
