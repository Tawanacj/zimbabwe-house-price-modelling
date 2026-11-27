import pandas as pd
from pathlib import Path

source = Path("data/raw/houses_raw.csv")
output = Path("data/raw/houses_price_review.csv")

df = pd.read_csv(source, dtype=str).fillna("")

# Preserve original values for audit purposes.
df["price_original"] = df["price"]
df["currency_original"] = df["currency"]
df["price_review_note"] = ""

# Only recover a price explicitly stated in the listing description.
mask = df["listing_id"].eq("CPC250308")

if mask.sum() == 1:
    df.loc[mask, "price"] = "30000"
    df.loc[mask, "currency"] = "USD"
    df.loc[mask, "price_review_note"] = (
        "Recovered from listing description: Kambuzuma 30k"
    )

# Flag the townhouse listing separately; do not delete it.
mask = df["listing_id"].eq("P23251439")
df.loc[mask, "price_review_note"] = (
    "Scope review: listing is a flat under townhouses, not houses"
)

# Flag the inconsistent reference.
mask = df["listing_id"].eq("KNP190385")
df.loc[mask, "price_review_note"] = (
    "Review listing ID: record ID differs from URL reference KNP205234"
)

df.to_csv(output, index=False)

missing = df[
    (df["price"].str.strip() == "") |
    (df["currency"].str.strip() == "")
]

print("=" * 65)
print("MISSING PRICE REVIEW COMPLETE")
print("=" * 65)
print("Total rows:", len(df))
print("Recovered CPC250308:", int(
    ((df["listing_id"] == "CPC250308") &
     (df["price"] == "30000") &
     (df["currency"] == "USD")).sum()
))
print("Rows still missing price or currency:", len(missing))
print("\nRemaining records:")
print(
    missing[["listing_id", "title", "price", "currency"]]
    .to_string(index=False)
)
print("\nReview file:", output)
print("Main dataset was not modified.")
