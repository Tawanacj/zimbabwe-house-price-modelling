import re
import pandas as pd
from pathlib import Path

SOURCE = Path("data/processed/houses_analytical_candidate.csv")
OUTPUT = Path("data/processed/description_measurement_audit_v4.csv")

# Match measurements such as:
# 3,641m2
# 1,750 m²
# 4. 15 acres
# 1,65 hectares
# 1,0298 hectares
# 1.9 hectares

NUMBER = (
    r"(?:"
    r"\d{1,3}(?:(?:,|\s)\d{3})+(?:\.\s*\d+)?"
    r"|\d+(?:[.,]\s*\d+)?"
    r")"
)

UNIT = (
    r"hectares?|hect|ha|acres?|"
    r"square\s*met(?:er|re)s?|"
    r"sq\.?\s*m(?:et(?:er|re)s?)?|"
    r"sqm|m²|m2"
)

PATTERN = re.compile(
    rf"(?P<number>{NUMBER})\s*(?P<unit>{UNIT})\b",
    re.IGNORECASE
)

LAND_CUES = [
    r"land\s*size",
    r"landsize",
    r"land\s*area",
    r"stand\s*size",
    r"plot\s*size",
    r"stand\s+measuring",
    r"plot\s+measuring",
    r"acres?\s+of\s+land",
    r"hectares?\s+of\s+land",
    r"square\s+met(?:er|re)s?\s+of\s+land",
    r"\b(?:sitting|sits|set|situated|located)\s+on\b",
    r"\bproperty\s+on\b",
    r"\bhome\s+on\b",
    r"\bhouse\s+on\b",
    r"\bstands?\s+on\b",
]

FLOOR_CUES = [
    r"under\s+roof",
    r"built\s+space",
    r"built\s+area",
    r"building\s+footprint",
    r"floor\s+area",
    r"floor\s+size",
    r"living\s+space",
    r"accommodation",
    r"of\s+built",
    r"building\s+\d",
    r"house\s+approximately",
    r"house\s+approx\.?",
    r"residence\s+approximately",
]

def clean_numbered_measurement_prefix(text):
    return re.sub(
        r"(?m)^(\\s*)\\d+\\.\\s+(?=\\d{3,}\\s*(?:m²|m2|sqm|square|sq\\.?|hectares?|hect|ha|acres?))",
        r"\\1",
        str(text)
    )


def normalize_number(raw):
    value = str(raw).strip()

    # Remove spaces around decimal separators:
    # "4. 15" -> "4.15"
    # "1, 65" -> "1,65"
    value = re.sub(r"\s+", "", value)

    # Both comma and dot: comma is thousands separator.
    # Example: 1,000.00 -> 1000.00
    if "," in value and "." in value:
        value = value.replace(",", "")

    elif "," in value:
        # Thousands separator: 16,500 -> 16500
        if re.fullmatch(r"\d{1,3}(?:,\d{3})+", value):
            value = value.replace(",", "")
        else:
            # Decimal comma: 1,65 -> 1.65
            value = value.replace(",", ".")

    return float(value)



def normalize_unit(unit):
    unit = unit.lower().strip()

    if "acre" in unit:
        return "acres"

    if "hect" in unit or unit == "ha":
        return "hectares"

    return "sqm"


def to_sqm(value, unit):
    if unit == "acres":
        return value * 4046.8564224

    if unit == "hectares":
        return value * 10000

    return value


def contains_cue(text, cues):
    return any(re.search(cue, text, re.IGNORECASE) for cue in cues)


def classify_measurement(description, start, end, unit):
    before = description[max(0, start - 65):start].lower()
    after = description[end:min(len(description), end + 65)].lower()

    # Strong land-size phrases immediately before the measurement.
    direct_land_before = [
        r"\bon\s*$",
        r"\bsitting\s+on\s*$",
        r"\b(?:sitting|sits|set)\s+on\s+(?:just\s+about|approximately|approx\.?)\s*$",
        r"\bsits\s+on\s*$",
        r"\bset\s+on\s*$",
        r"\bsituated\s+on\s*$",
        r"\bland\s*size\s*[:\-]?\s*$",
        r"\blandsize\s*[:\-]?\s*$",
        r"\bstand\s*size\s*[:\-]?\s*$",
        r"\bplot\s*size\s*[:\-]?\s*$",
    ]

    # Strong floor-size phrases immediately before the measurement.
    direct_floor_before = [
        r"\bhouse\s+approximately\s*$",
        r"\bhouse\s+approx\.?\s*$",
        r"\bbuilding\s*$",
        r"\bbuilding\s+of\s*$",
        r"\bfloor\s+area\s*[:\-]?\s*$",
        r"\bfloor\s+size\s*[:\-]?\s*$",
        r"\bliving\s+space\s+of\s*$",
        r"\baccommodation\s+of\s*$",
        r"\bresidence\s+of\s*$",
    ]

    # Strong evidence immediately after the measurement.
    direct_land_after = [
        r"^\s*(?:stand|plot|land)\b",
        r"^\s*(?:of\s+)?land\b",
    ]

    direct_floor_after = [
        r"^\s*(?:under\s+roof|of\s+living\s+space)\b",
        r"^\s*(?:of\s+)?(?:built|building)\s+area\b",
        r"^\s*(?:of\s+)?accommodation\b",
        r"^\s*of\s+(?:solidly\s+built\s+)?accommodation\b",
        r"^\s*(?:living\s+space|floor\s+area)\b",
    ]

    def matches_any(text, patterns):
        return any(
            re.search(pattern, text, re.IGNORECASE)
            for pattern in patterns
        )

    land_before = matches_any(before, direct_land_before)
    floor_before = matches_any(before, direct_floor_before)
    land_after = matches_any(after, direct_land_after)
    floor_after = matches_any(after, direct_floor_after)

    # Explicit wording directly attached to this measurement takes priority.
    if land_before or land_after:
        if not floor_before and not floor_after:
            return "possible_land_size", "direct_land_phrase"

    if floor_before or floor_after:
        if not land_before and not land_after:
            return "possible_floor_size", "direct_floor_phrase"

    # Explicit land labels elsewhere in the local phrase.
    if re.search(r"\b(?:landsize|land\s+size|stand\s+size|plot\s+size)\b", before):
        return "possible_land_size", "nearby_land_label"

    if re.search(r"\b(?:under\s+roof|floor\s+area|living\s+space|building\s+footprint)\b", after):
        return "possible_floor_size", "nearby_floor_label"

    # Acres and hectares are normally land measurements, but retain
    # an audit trail for them.
    if unit in ("acres", "hectares"):
        return "possible_land_size", "acreage_or_hectare_measurement"

    return "ambiguous_manual_review", "insufficient_or_conflicting_evidence"



def main():
    df = pd.read_csv(SOURCE)

    records = []

    for _, row in df.iterrows():
        description = row.get("description", "")

        if pd.isna(description):
            continue

        original_description = str(description)

        # Clean numbered-list prefixes before measurement extraction.
        # The original source description remains unchanged.
        description = clean_numbered_measurement_prefix(
            original_description
        )

        for match in PATTERN.finditer(description):
            raw_number = match.group("number")
            raw_unit = match.group("unit")

            value = normalize_number(raw_number)
            unit = normalize_unit(raw_unit)
            value_sqm = to_sqm(value, unit)

            suggested_type, evidence = classify_measurement(
                description,
                match.start(),
                match.end(),
                unit
            )

            records.append({
                "listing_id": row.get("listing_id"),
                "title": row.get("title"),
                "original_measurement": match.group(0),
                "normalized_value": value,
                "normalized_unit": unit,
                "value_sqm": round(value_sqm, 2),
                "suggested_type": suggested_type,
                "evidence": evidence,
                "context": description[
                    max(0, match.start() - 90):
                    min(len(description), match.end() + 90)
                ],
                "manual_review_required": (
                    suggested_type == "ambiguous_manual_review"
                )
            })

    result = pd.DataFrame(records)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUTPUT, index=False)

    print("=" * 70)
    print("V3 DESCRIPTION MEASUREMENT AUDIT COMPLETE")
    print("=" * 70)

    print("Total measurements:", len(result))
    print("Unique listings:", result["listing_id"].nunique())

    print("\nCLASSIFICATION RESULTS:")
    print(result["suggested_type"].value_counts().to_string())

    print("\nUNIT DISTRIBUTION:")
    print(result["normalized_unit"].value_counts().to_string())

    print("\nIMPORTANT EXAMPLES:")
    examples = [
        "JPC241498",
        "PGP228521",
        "EK0037",
        "JSPP257368",
        "FTPA256455",
        "RWS249238",
        "PGP246447",
        "RDR256649",
        "RRT232338",
    ]

    print(
        result[result["listing_id"].astype(str).isin(examples)][
            [
                "listing_id",
                "original_measurement",
                "normalized_value",
                "normalized_unit",
                "value_sqm",
                "suggested_type",
                "evidence",
            ]
        ].to_string(index=False)
    )

    print("\nOUTPUT FILE:")
    print(OUTPUT)


if __name__ == "__main__":
    main()
