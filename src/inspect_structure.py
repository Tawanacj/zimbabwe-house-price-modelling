
import requests
import json
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, parse_qs

URL = "https://www.property.co.zw/houses-for-sale"

HEADERS = {
    "User-Agent": "AcademicResearchHousePriceProject/1.0"
}

response = requests.get(URL, headers=HEADERS, timeout=30)
response.raise_for_status()

soup = BeautifulSoup(response.text, "lxml")


def find_listings(data):
    """Find RealEstateListing objects inside JSON-LD."""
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


listings = []

for script in soup.find_all(
    "script",
    type="application/ld+json"
):
    try:
        data = json.loads(script.string or script.get_text())
        listings.extend(find_listings(data))
    except (json.JSONDecodeError, TypeError):
        continue

print("=" * 60)
print("LISTING STRUCTURE")
print("=" * 60)

print("Listings found:", len(listings))

if listings:
    listing = listings[0]

    print("\nTOP-LEVEL FIELDS:")
    print(list(listing.keys()))

    print("\nFIRST LISTING:")
    print(json.dumps(listing, indent=2)[:7000])

    print("\nPROPERTY DETAILS:")
    print(json.dumps(listing.get("about", {}), indent=2))

    print("\nPHOTO INFORMATION:")
    print(json.dumps(listing.get("image", []), indent=2)[:2000])


print("\n" + "=" * 60)
print("PAGINATION LINKS")
print("=" * 60)

for link in soup.find_all("a", href=True):
    href = urljoin(URL, link["href"])
    parsed = urlparse(href)

    if (
        "page" in parsed.path.lower()
        or "page" in parsed.query.lower()
        or "pagination" in " ".join(link.get("class", [])).lower()
        or link.get("rel") == ["next"]
    ):
        print(
            link.get_text(" ", strip=True),
            "=>",
            href
        )

print("\nREL NEXT:")
for link in soup.find_all("a", rel="next"):
    print(urljoin(URL, link["href"]))

print("\nInspection complete.")

