import pandas as pd
from pathlib import Path

SOURCE = Path("data/processed/description_measurement_audit_v3.csv")

df = pd.read_csv(SOURCE)

print("=" * 75)
print("DESCRIPTION MEASUREMENT QUALITY CONTROL")
print("=" * 75)

print("\n1. OVERALL COUNTS")
print("Measurements:", len(df))
print("Unique listings:", df["listing_id"].nunique())

print("\n2. CLASSIFICATION COUNTS")
print(df["suggested_type"].value_counts().to_string())

print("\n3. LISTINGS WITH MULTIPLE MEASUREMENTS")
counts = df.groupby("listing_id").size()
multiple = counts[counts > 1]

print("Listings with multiple measurements:", len(multiple))
print("Measurements in those listings:", int(multiple.sum()))

print("\n4. REPEATED IDENTICAL MEASUREMENTS")
duplicates = df[
    df.duplicated(
        subset=["listing_id", "normalized_value", "normalized_unit"],
        keep=False
    )
].sort_values(["listing_id", "normalized_value"])

print("Repeated measurement records:", len(duplicates))

if not duplicates.empty:
    print(
        duplicates[
            ["listing_id", "original_measurement",
             "normalized_value", "normalized_unit", "suggested_type"]
        ].head(30).to_string(index=False)
    )

print("\n5. POSSIBLY UNUSUAL LAND MEASUREMENTS")
land = df[df["suggested_type"] == "possible_land_size"]

unusual_land = land[
    (land["value_sqm"] < 50) |
    (land["value_sqm"] > 100000)
]

print("Unusual land measurements:", len(unusual_land))

if not unusual_land.empty:
    print(
        unusual_land[
            ["listing_id", "original_measurement", "value_sqm", "context"]
        ].to_string(index=False)
    )

print("\n6. POSSIBLY UNUSUAL FLOOR MEASUREMENTS")
floor = df[df["suggested_type"] == "possible_floor_size"]

unusual_floor = floor[
    (floor["value_sqm"] < 20) |
    (floor["value_sqm"] > 5000)
]

print("Unusual floor measurements:", len(unusual_floor))

if not unusual_floor.empty:
    print(
        unusual_floor[
            ["listing_id", "original_measurement", "value_sqm", "context"]
        ].to_string(index=False)
    )

print("\n7. ACREAGE AND HECTARE CONVERSIONS")
area = df[df["normalized_unit"].isin(["acres", "hectares"])]

print(
    area[
        ["listing_id", "original_measurement",
         "normalized_value", "normalized_unit", "value_sqm",
         "suggested_type"]
    ].to_string(index=False)
)

print("\n8. REMAINING AMBIGUOUS MEASUREMENTS")
ambiguous = df[df["suggested_type"] == "ambiguous_manual_review"]

print("Ambiguous measurements:", len(ambiguous))
print(
    ambiguous[
        ["listing_id", "original_measurement", "value_sqm", "context"]
    ].head(40).to_string(index=False)
)

print("\nQUALITY CONTROL REPORT COMPLETE")
