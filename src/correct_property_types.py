import pandas as pd
from pathlib import Path

source = Path("data/raw/property_type_review.csv")
output = Path("data/raw/property_type_review_corrected.csv")

df = pd.read_csv(source, dtype=str).fillna("")

# Description-only keyword matches should not determine the main property type.
# Revert these records to their URL-based category.
pattern = r"\b(flat|apartment|apartments)\b"

title_match = df["title"].str.contains(pattern, case=False, regex=True)
description_match = df["description"].str.contains(
    pattern, case=False, regex=True
)

description_only = (
    df["property_type"].eq("FLAT_APARTMENT")
    & ~title_match
    & description_match
)

df.loc[description_only, "property_type"] = df.loc[
    description_only, "url_category"
].map({
    "HOUSES": "HOUSE",
    "TOWNHOUSES": "TOWNHOUSE_CLUSTER"
}).fillna("REVIEW_REQUIRED")

df.loc[description_only, "classification_note"] = (
    "Description mentions flat/apartment, but title does not; "
    "provisional URL-based classification"
)

# Manually reviewed title matches.
overrides = {
    "PRF239912": "FLAT_APARTMENT",
    "PEX162529": "FLAT_APARTMENT",
    "BRE258436": "FLAT_APARTMENT",
    "GAT257976": "HOUSE",
    "LEG258920": "FLAT_APARTMENT",
    "GLRE235783": "TOWNHOUSE_CLUSTER",
    "GAT231558": "TOWNHOUSE_CLUSTER",
    "LEG239510": "FLAT_APARTMENT",
    "P23251439": "FLAT_APARTMENT",
    "GDW259682": "FLAT_APARTMENT",
}

for listing_id, property_type in overrides.items():
    mask = df["listing_id"].eq(listing_id)
    if mask.sum() == 1:
        df.loc[mask, "property_type"] = property_type
        df.loc[mask, "classification_note"] = (
            "Manually reviewed title and description"
        )
    else:
        print(
            "WARNING: Expected exactly one record for",
            listing_id,
            "- found",
            mask.sum()
        )

df.to_csv(output, index=False)

print("=" * 65)
print("CORRECTED PROPERTY TYPE REVIEW")
print("=" * 65)
print("\nProperty type counts:")
print(df["property_type"].value_counts().to_string())

print("\nCorrections applied:")
print("Description-only matches reverted:", int(description_only.sum()))
print("Manual title reviews:", len(overrides))

print("\nOutput:", output)
print("Original raw dataset was not modified.")
