
import pandas as pd
import re
from pathlib import Path

SOURCE = Path("data/processed/houses_analytical_candidate.csv")
OUT = Path("data/processed")

df = pd.read_csv(SOURCE)

pattern = re.compile(
    r"(?P<number>\d[\d,]*(?:\.\d+)?)\s*"
    r"(?P<unit>hectares?|ha|acres?|m²|m2|sqm|sq\.?\s*m)\b",
    re.IGNORECASE
)

# Explicit phrases strongly associated with land
LAND_PATTERNS = [
    r"\bstand\b",
    r"\bplot\b",
    r"\bland\b",
    r"\berf\b",
    r"\bstand size\b",
    r"\bland size\b",
    r"\bstands?\b",
    r"\bacreage\b"
]

# Explicit phrases strongly associated with building area
FLOOR_PATTERNS = [
    r"\bliving space\b",
    r"\bliving area\b",
    r"\bfloor area\b",
    r"\bfloor size\b",
    r"\bfloor space\b",
    r"\bbuilding area\b",
    r"\bbuilding size\b",
    r"\bbuilding footprint\b",
    r"\bbuilt[- ]up area\b"
]

def convert_sqm(value, unit):
    unit = unit.lower().replace(" ", "").replace(".", "")

    if unit in ["m2", "m²", "sqm"]:
        return value
    if unit in ["ha", "hectare", "hectares"]:
        return value * 10000
    if unit in ["acre", "acres"]:
        return value * 4046.8564224

    return None


def classify(text, match):
    # Examine a narrower context around the measurement
    start = max(0, match.start() - 70)
    end = min(len(text), match.end() + 70)
    context = text[start:end].lower()

    land = any(re.search(p, context) for p in LAND_PATTERNS)
    floor = any(re.search(p, context) for p in FLOOR_PATTERNS)

    # Prefer the nearest relevant phrase
    before = text[start:match.start()].lower()
    after = text[match.end():end].lower()

    land_distance = min(
        [abs(match.start() - (start + m.start()))
         for p in LAND_PATTERNS
         for m in re.finditer(p, before)]
        + [abs((match.end() + m.start()) - match.end())
           for p in LAND_PATTERNS
           for m in re.finditer(p, after)]
        + [999999]
    )

    floor_distance = min(
        [abs(match.start() - (start + m.start()))
         for p in FLOOR_PATTERNS
         for m in re.finditer(p, before)]
        + [abs((match.end() + m.start()) - match.end())
           for p in FLOOR_PATTERNS
           for m in re.finditer(p, after)]
        + [999999]
    )

    if land and not floor:
        return "possible_land_size", context

    if floor and not land:
        return "possible_floor_size", context

    if land and floor:
        if land_distance < floor_distance:
            return "possible_land_size", context
        if floor_distance < land_distance:
            return "possible_floor_size", context

    # A standalone acreage measurement is a land candidate,
    # but it is not automatically accepted.
    if re.search(r"\b(acres?|hectares?|ha)\b", match.group(0), re.I):
        return "land_size_manual_review", context

    return "ambiguous_manual_review", context


records = []

for _, row in df.iterrows():
    description = str(row.get("description", ""))

    if description.lower() == "nan":
        continue

    for match in pattern.finditer(description):
        number = float(match.group("number").replace(",", ""))
        unit = match.group("unit")

        suggestion, context = classify(description, match)

        records.append({
            "listing_id": row["listing_id"],
            "title": row["title"],
            "original_measurement": match.group(0),
            "numeric_value": number,
            "original_unit": unit,
            "value_sqm": round(convert_sqm(number, unit), 2),
            "suggested_type": suggestion,
            "context": context
        })

audit = pd.DataFrame(records)

if audit.empty:
    raise ValueError("No measurements extracted.")

audit.to_csv(
    OUT / "description_measurement_audit_v2.csv",
    index=False
)

print("=" * 70)
print("IMPROVED MEASUREMENT AUDIT COMPLETE")
print("=" * 70)

print("Total measurements:", len(audit))
print("Unique listings:", audit["listing_id"].nunique())

print("\nCLASSIFICATION RESULTS:")
print(audit["suggested_type"].value_counts().to_string())

print("\nEXAMPLE LISTINGS:")
examples = [
    "PGP228521", "LEG259830", "LEG253352",
    "TPR258344", "LEG259103", "RWS257891",
    "CAMI252312", "JPC241498"
]

print(
    audit[audit.listing_id.astype(str).isin(examples)][
        ["listing_id", "original_measurement", "value_sqm",
         "suggested_type"]
    ].to_string(index=False)
)

print("\nSaved:", OUT / "description_measurement_audit_v2.csv")

