
import argparse
import csv
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.property.co.zw/houses-for-sale"
PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data" / "raw"
IMAGE_DIR = PROJECT_DIR / "images"

CSV_FILE = DATA_DIR / "houses_raw.csv"
LOG_FILE = DATA_DIR / "collection_log.csv"

HEADERS = {
    "User-Agent": "AcademicResearchHousePriceProject/1.0"
}

PAGE_DELAY = 2
IMAGE_DELAY = 1
MAX_PAGES = 150
MAX_IMAGES = 3

FIELDS = [
    "listing_id",
    "title",
    "price",
    "currency",
    "city",
    "suburb",
    "region",
    "country",
    "bedrooms",
    "bathrooms",
    "land_size",
    "land_size_unit",
    "floor_size",
    "floor_size_unit",
    "date_posted",
    "description",
    "listing_url",
    "image_urls",
    "image_files",
    "property_features",
    "seller",
    "collection_date",
]


def find_listings(data):
    results = []

    if isinstance(data, dict):
        if data.get("@type") == "RealEstateListing":
            results.append(data)

        for value in data.values():
            results.extend(find_listings(value))

    elif isinstance(data, list):
        for item in data:
            results.extend(find_listings(item))

    return results


def get_size(value):
    if isinstance(value, dict):
        return (
            value.get("value"),
            value.get("unitText")
        )
    return None, None


def extract_features(description):
    text = description.lower()

    keywords = {
        "swimming_pool": ["pool", "swimming pool"],
        "borehole": ["borehole"],
        "solar": ["solar", "solar panels"],
        "garage": ["garage", "lockup garage"],
        "carport": ["carport"],
        "garden": ["garden", "landscaped garden"],
        "security": ["security", "walled", "gated"],
        "fireplace": ["fireplace"],
        "cottage": ["cottage"],
        "air_conditioning": ["air conditioning", "air conditioner"],
        "staff_quarters": ["staff quarters"],
    }

    return {
        feature: int(any(word in text for word in words))
        for feature, words in keywords.items()
    }


def extract_record(item):
    offer = item.get("offers") or {}
    about = item.get("about") or {}
    address = about.get("address") or {}

    if isinstance(offer, list):
        offer = offer[0] if offer else {}

    if not isinstance(offer, dict):
        offer = {}

    if not isinstance(about, dict):
        about = {}

    if not isinstance(address, dict):
        address = {}

    land_value, land_unit = get_size(
        about.get("lotSize") or about.get("landSize")
    )

    floor_value, floor_unit = get_size(
        about.get("floorSize")
    )

    description = (
        item.get("description")
        or about.get("description")
        or ""
    )

    images = item.get("image") or about.get("image") or []

    if isinstance(images, str):
        images = [images]

    images = list(dict.fromkeys(
        urljoin(BASE_URL, image)
        for image in images
        if isinstance(image, str)
    ))

    identifier = (
        item.get("identifier")
        or offer.get("serialNumber")
    )

    if not identifier:
        return None

    price = offer.get("price")
    try:
        price = float(str(price).replace(",", ""))
    except (ValueError, TypeError):
        price = None

    features = extract_features(description)

    return {
        "listing_id": str(identifier),
        "title": item.get("name", ""),
        "price": price,
        "currency": offer.get("priceCurrency", ""),
        "city": "",
        "suburb": address.get("addressLocality", ""),
        "region": address.get("addressRegion", ""),
        "country": address.get("addressCountry", ""),
        "bedrooms": about.get("numberOfBedrooms"),
        "bathrooms": about.get("numberOfBathroomsTotal"),
        "land_size": land_value,
        "land_size_unit": land_unit,
        "floor_size": floor_value,
        "floor_size_unit": floor_unit,
        "date_posted": item.get("datePosted", ""),
        "description": description,
        "listing_url": item.get("url", ""),
        "image_urls": json.dumps(images),
        "image_files": "",
        "property_features": json.dumps(features),
        "seller": (
            offer.get("seller", {}).get("name", "")
            if isinstance(offer.get("seller"), dict)
            else ""
        ),
        "collection_date": datetime.now(
            timezone.utc
        ).isoformat(),
    }


def save_csv(records):
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    with CSV_FILE.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=FIELDS
        )
        writer.writeheader()
        writer.writerows(records)


def download_images(records):
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)

    session = requests.Session()
    session.headers.update(HEADERS)

    for index, record in enumerate(records, start=1):
        listing_id = record["listing_id"]
        folder = IMAGE_DIR / listing_id
        folder.mkdir(parents=True, exist_ok=True)

        urls = json.loads(record["image_urls"])
        downloaded = []

        for image_number, url in enumerate(
            urls[:MAX_IMAGES],
            start=1
        ):
            extension = Path(url.split("?")[0]).suffix.lower()

            if extension not in [".jpg", ".jpeg", ".png", ".webp"]:
                extension = ".webp"

            filename = f"{listing_id}_{image_number:02d}{extension}"
            image_path = folder / filename

            if image_path.exists():
                downloaded.append(str(image_path.relative_to(PROJECT_DIR)))
                continue

            try:
                response = session.get(
                    url,
                    timeout=30
                )
                response.raise_for_status()

                content_type = response.headers.get(
                    "Content-Type", ""
                )

                if not content_type.startswith("image/"):
                    continue

                image_path.write_bytes(response.content)

                downloaded.append(
                    str(image_path.relative_to(PROJECT_DIR))
                )

                print(f"  Downloaded: {listing_id}/{filename}")

            except requests.RequestException as error:
                print(f"  Image failed: {listing_id}: {error}")

            time.sleep(IMAGE_DELAY)

        record["image_files"] = json.dumps(downloaded)

        # Keep the CSV updated during image downloads.
        save_csv(records)

        print(
            f"Images: {index}/{len(records)} "
            f"| {len(downloaded)} saved"
        )


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Number of unique listings; 0 means all"
    )

    parser.add_argument(
        "--full",
        action="store_true",
        help="Collect the full available dataset"
    )

    parser.add_argument(
        "--images",
        action="store_true",
        help="Download up to three images per listing"
    )

    args = parser.parse_args()

    limit = 0 if args.full else args.limit

    session = requests.Session()
    session.headers.update(HEADERS)

    records = {}

    if CSV_FILE.exists():
        with CSV_FILE.open(
            newline="",
            encoding="utf-8"
        ) as file:
            for row in csv.DictReader(file):
                records[row["listing_id"]] = row

        print("Loaded existing records:", len(records))
    empty_pages = 0
    advertised_total = None

    log_rows = []

    print("Starting property collection...")

    for page in range(1, MAX_PAGES + 1):

        if limit and len(records) >= limit:
            break

        url = f"{BASE_URL}?page={page}"

        print(f"\nCollecting page {page}: {url}")

        try:
            response = session.get(
                url,
                timeout=30
            )
            response.raise_for_status()
        except requests.RequestException as error:
            print("Page request failed:", error)
            break

        soup = BeautifulSoup(response.text, "lxml")

        if page == 1 and soup.title:
            match = re.search(
                r"([\d,]+)\s+listings",
                soup.title.get_text(" ", strip=True),
                re.I
            )

            if match:
                advertised_total = int(
                    match.group(1).replace(",", "")
                )

            print("Advertised listings:", advertised_total)

        page_listings = []

        for script in soup.find_all(
            "script",
            type="application/ld+json"
        ):
            try:
                data = json.loads(
                    script.string or script.get_text()
                )
                page_listings.extend(find_listings(data))

            except (json.JSONDecodeError, TypeError):
                continue

        new_count = 0

        for item in page_listings:
            record = extract_record(item)

            if not record:
                continue

            listing_id = record["listing_id"]

            if listing_id not in records:
                records[listing_id] = record
                new_count += 1

                if limit and len(records) >= limit:
                    break

        print("Structured records:", len(page_listings))
        print("New unique records:", new_count)
        print("Total unique records:", len(records))

        log_rows.append({
            "page": page,
            "http_status": response.status_code,
            "structured_records": len(page_listings),
            "new_unique_records": new_count,
            "total_unique_records": len(records),
            "collection_date": datetime.now(
                timezone.utc
            ).isoformat()
        })

        # Save progress after every page.
        save_csv(list(records.values()))

        if new_count == 0:
            empty_pages += 1
        else:
            empty_pages = 0

        if empty_pages >= 2:
            print("Two pages without new listings. Stopping.")
            break

        if advertised_total and len(records) >= advertised_total:
            print("Advertised listing count reached.")
            break

        if page < MAX_PAGES:
            time.sleep(PAGE_DELAY)

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if log_rows:
        with LOG_FILE.open(
            "w",
            newline="",
            encoding="utf-8"
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=log_rows[0].keys()
            )
            writer.writeheader()
            writer.writerows(log_rows)

    final_records = list(records.values())

    if args.images:
        download_images(final_records)

    save_csv(final_records)

    print("\n" + "=" * 50)
    print("COLLECTION COMPLETE")
    print("Advertised listings:", advertised_total)
    print("Unique records collected:", len(final_records))
    print("CSV:", CSV_FILE)
    print("Log:", LOG_FILE)
    print("Images directory:", IMAGE_DIR)
    print("=" * 50)


if __name__ == "__main__":
    main()

