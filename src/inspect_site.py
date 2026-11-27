
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

URL = "https://www.property.co.zw/houses-for-sale"

headers = {
    "User-Agent": "AcademicResearchHousePriceProject/1.0"
}

print("Connecting to Property.co.zw...")

response = requests.get(
    URL,
    headers=headers,
    timeout=30
)

print("HTTP status:", response.status_code)
response.raise_for_status()

soup = BeautifulSoup(response.text, "lxml")

print("\nPAGE TITLE:")
print(soup.title.get_text(strip=True) if soup.title else "Not found")

print("\nPAGE SIZE:")
print(len(response.text))

print("\nLISTING LINKS:")

count = 0

for link in soup.find_all("a", href=True):
    href = urljoin(URL, link["href"])
    text = link.get_text(" ", strip=True)

    if "property.co.zw" in href and text:
        print(text[:100], "=>", href)
        count += 1

    if count >= 40:
        break

print("\nJSON-LD DATA:")

for script in soup.find_all(
    "script",
    type="application/ld+json"
):
    print(script.get_text()[:1000])

print("\nInspection complete.")

