
import pandas as pd
import re
from pathlib import Path

# =========================================================
# ZIMBABWE HOUSE PRICE MODELLING
# DESCRIPTION MEASUREMENT EXTRACTION
# =========================================================

SOURCE = Path("data/processed/houses_analytical_candidate.csv")
OUT = Path("data/processed")

df = pd.read_csv(SOURCE)

# Supports m2, m², sqm, sq m, hectares, ha and acres.
pattern = re.compile(
    r"(?P<number>\d[\d,]*(?:\.\d+)?)\s*"
    r"(?P<unit>hectares?|ha|acres?|m²|m2|sqm|sq\.?\s*m)\b",
    re.IGNORECASE
)

land_cues = [
    "stand", "plot", "land", "erf", "acreage",
    "parcel", "lot size", "land size"
]

floor_cues = [
    "floor area", "floor size", "floor space",
    "building area", "building size",
    "building footprint", "living space",
    "living area", "built-up area"
]

def to_square_metres(number, unit):
    unit = unit.lower().replace(" ", "").replace(".", "")

    if unit in ["m2", "m²", "sqm"]:
        return number
    if unit in ["ha", "hectare", "hectares"]:
        return number * 10000
    if unit in ["acre", "acres"]:
        return number * 4046.8564224

    return None


def classify_measurement(context):
    text = context.lower()

    has_land = any(cue in text for cue in land_cues)
    has_floor = any(cue in text for cue in floor_cues)

    if has_land and not has_floor:
        return "possible_land_size"

    if has_floor and not has_land:
        return "possible_floor_size"

    return "ambiguous_manual_review"


records = []

for _, row in df.iterrows():
    description = str(row.get("description", ""))

    if description.lower() == "nan":
        continue

    for match in pattern.finditer(description):
        number = float(match.group("number").replace(",", ""))
        unit = match.group("unit")

        start = max(0, match.start() - 110)
        end = min(len(description), match.end() + 110)

        context = description[start:end]
        suggestion = classify_measurement(context)

        records.append({
            "listing_id": row["listing_id"],
            "title": row["title"],
            "original_measurement": match.group(0),
            "numeric_value": number,
            "original_unit": unit,
            "value_sqm": round(
                to_square_metres(number, unit), 2
            ),
            "suggested_type": suggestion,
            "context": context
        })

audit = pd.DataFrame(records)

if audit.empty:
    raise ValueError("No description measurements were extracted.")

audit.to_csv(
    OUT / "description_measurement_audit.csv",
    index=False
)

print("=" * 70)
print("DESCRIPTION MEASUREMENT EXTRACTION COMPLETE")
print("=" * 70)

print("Total measurements:", len(audit))
print("Unique listings:", audit["listing_id"].nunique())

print("\nSUGGESTED MEASUREMENT TYPES:")
print(audit["suggested_type"].value_counts().to_string())

print("\nEXTRACTION UNIT DISTRIBUTION:")
print(audit["original_unit"].value_counts().to_string())

print("\nEXAMPLES:")
print(
    audit[
        [
            "listing_id",
            "original_measurement",
            "value_sqm",
            "suggested_type"
        ]
    ].head(20).to_string(index=False)
)

print("\nOutput:")
print(OUT / "description_measurement_audit.csv")

