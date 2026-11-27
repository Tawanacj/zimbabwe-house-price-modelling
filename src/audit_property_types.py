import pandas as pd
from pathlib import Path

path = Path("data/raw/houses_price_review.csv")
df = pd.read_csv(path, dtype=str).fillna("")

url = df["listing_url"].str.lower()
title = df["title"].str.lower()

df["url_category"] = "OTHER"
df.loc[url.str.contains("/for-sale/houses-", regex=False), "url_category"] = "HOUSES"
df.loc[url.str.contains("/for-sale/townhouses-", regex=False), "url_category"] = "TOWNHOUSES"

keywords = r"\b(townhouse|town house|flat|apartment|duplex|cluster unit)\b"
df["title_scope_flag"] = title.str.contains(keywords, regex=True, na=False)

print("=" * 65)
print("PROPERTY TYPE CLASSIFICATION")
print("=" * 65)

print("\nURL CATEGORY COUNTS")
print(df["url_category"].value_counts().to_string())

print("\nURL CATEGORY BY TITLE KEYWORD FLAG")
print(pd.crosstab(
    df["url_category"],
    df["title_scope_flag"],
    margins=True
).to_string())

print("\nTOWNHOUSE-CATEGORY URL RECORDS")
townhouses = df[df["url_category"] == "TOWNHOUSES"]
print("Count:", len(townhouses))
print(townhouses[["listing_id", "title", "listing_url"]].to_string(index=False))

print("\nHOUSES-CATEGORY URLS WITH PROPERTY-TYPE KEYWORDS IN TITLE")
review = df[
    (df["url_category"] == "HOUSES") &
    (df["title_scope_flag"])
]
print("Count:", len(review))
print(review[["listing_id", "title", "listing_url"]].to_string(index=False))

print("\nOTHER OR UNCLASSIFIED URLS")
other = df[df["url_category"] == "OTHER"]
print("Count:", len(other))
print(other[["listing_id", "title", "listing_url"]].to_string(index=False))

print("\nNo files were modified.")
