
import requests
import json
import time
from bs4 import BeautifulSoup

BASE_URL = "https://www.property.co.zw/houses-for-sale"

HEADERS = {
    "User-Agent": "AcademicResearchHousePriceProject/1.0"
}

session = requests.Session()
session.headers.update(HEADERS)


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


all_ids = set()

for page in range(1, 6):

    url = f"{BASE_URL}?page={page}"

    print(f"\nChecking page {page}: {url}")

    try:
        response = session.get(url, timeout=30)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")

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

        page_ids = {
            str(item.get("identifier"))
            for item in page_listings
            if item.get("identifier")
        }

        new_ids = page_ids - all_ids
        all_ids.update(page_ids)

        print("HTTP status:", response.status_code)
        print("Structured records:", len(page_listings))
        print("Unique IDs:", len(page_ids))
        print("New unique IDs:", len(new_ids))
        print("Total unique IDs so far:", len(all_ids))

        if page == 1:
            print(
                "Page title:",
                soup.title.get_text(strip=True)
                if soup.title else "Not found"
            )

    except requests.RequestException as error:
        print("Request failed:", error)
        break

    if page < 5:
        time.sleep(2)

print("\n" + "=" * 45)
print("PAGINATION TEST COMPLETE")
print("Total unique listings:", len(all_ids))
print("=" * 45)

