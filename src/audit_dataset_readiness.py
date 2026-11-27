import pandas as pd
from pathlib import Path

path = Path("data/raw/houses_price_review.csv")
df = pd.read_csv(path, dtype=str).fillna("")

df["price_num"] = pd.to_numeric(
    df["price"].str.replace(",", "", regex=False).str.replace("$", "", regex=False),
    errors="coerce"
)

currency = df["currency"].str.strip().str.upper()

valid_price = df["price_num"].notna() & (df["price_num"] > 0)
valid_currency = currency.ne("")
usd = currency.eq("USD")

# Potential scope issues for manual review only.
scope_pattern = (
    r"\b(flat|apartment|townhouse|town house|cluster unit|duplex)\b"
)

scope_review = (
    df["title"].str.contains(scope_pattern, case=False, na=False, regex=True)
    | df["listing_url"].str.contains(scope_pattern, case=False, na=False, regex=True)
)

print("=" * 65)
print("DATASET READINESS AUDIT")
print("=" * 65)
print("Total records:", len(df))
print("Records with positive numeric prices:", int(valid_price.sum()))
print("Records with currency recorded:", int(valid_currency.sum()))
print("Records priced in USD:", int(usd.sum()))
print("Records with both valid price and USD currency:",
      int((valid_price & usd).sum()))
print("Records missing price or currency:",
      int((~valid_price | ~valid_currency).sum()))
print("Potential property-type scope reviews:", int(scope_review.sum()))

print("\nCURRENCY DISTRIBUTION")
print(currency.replace("", "[blank]").value_counts().to_string())

print("\nRECORDS NEEDING PRICE/CURRENCY REVIEW")
print(
    df.loc[~valid_price | ~valid_currency,
           ["listing_id", "title", "price", "currency"]]
    .to_string(index=False)
)

print("\nPOTENTIAL PROPERTY-TYPE SCOPE REVIEWS")
print(
    df.loc[scope_review,
           ["listing_id", "title", "listing_url"]]
    .to_string(index=False)
)

print("\nNo files were modified.")
