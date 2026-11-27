
import pandas as pd
from pathlib import Path

# =========================================================
# ZIMBABWE HOUSE PRICE MODELLING
# REVISED ANALYTICAL DATASET CONSTRUCTION
# =========================================================

RAW = Path("data/raw/houses_raw.csv")
CLASSIFICATIONS = Path("data/processed/all_property_classifications.csv")
FULLY = Path("data/processed/houses_raw_fully_classified.csv")

OUT = Path("data/processed")
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------
# MANUAL DUPLICATE DECISIONS
# These decisions affect derived outputs only.
# Original source files remain unchanged.
# ---------------------------------------------------------

duplicate_decisions = [
    {
        "listing_id": "PRCL222882",
        "duplicate_group": "PRCL171411_PRCL222882",
        "duplicate_status": "confirmed_relisting_representative",
        "duplicate_of": "",
        "decision": "Retain as representative in separate analysis",
        "reason": "Same underlying Rusape multi-dwelling property as PRCL171411. Newer listing with land size populated."
    },
    {
        "listing_id": "PRCL171411",
        "duplicate_group": "PRCL171411_PRCL222882",
        "duplicate_status": "confirmed_duplicate",
        "duplicate_of": "PRCL222882",
        "decision": "Duplicate audit only",
        "reason": "Same underlying property as PRCL222882. Do not count as an independent property."
    },
    {
        "listing_id": "DIP259964",
        "duplicate_group": "TSK248866_DIP259964",
        "duplicate_status": "probable_duplicate_representative",
        "duplicate_of": "",
        "decision": "Retain provisionally in analytical candidate",
        "reason": "Newer Arlington listing; strong description and location match with TSK248866."
    },
    {
        "listing_id": "TSK248866",
        "duplicate_group": "TSK248866_DIP259964",
        "duplicate_status": "probable_duplicate",
        "duplicate_of": "DIP259964",
        "decision": "Duplicate audit only pending final verification",
        "reason": "Strong match with DIP259964, but advertised price and property measurements differ."
    }
]

print("=" * 70)
print("BUILDING REVISED ANALYTICAL DATASET")
print("=" * 70)

# ---------------------------------------------------------
# LOAD SOURCE FILES
# ---------------------------------------------------------

raw = pd.read_csv(RAW)
classes = pd.read_csv(CLASSIFICATIONS)
fully = pd.read_csv(FULLY)

print("Raw listings:", len(raw))
print("Classifications:", len(classes))
print("Fully classified:", len(fully))

# ---------------------------------------------------------
# VALIDATE SOURCE FILES
# ---------------------------------------------------------

for name, data in [
    ("Raw", raw),
    ("Classifications", classes),
    ("Fully classified", fully)
]:
    assert data["listing_id"].notna().all(), f"{name}: Missing IDs"
    assert data["listing_id"].is_unique, f"{name}: Duplicate IDs"

assert set(raw.listing_id) == set(classes.listing_id)
assert set(raw.listing_id) == set(fully.listing_id)

# ---------------------------------------------------------
# MERGE CLASSIFICATIONS AND DUPLICATE FLAGS
# ---------------------------------------------------------

df = raw.merge(
    classes,
    on="listing_id",
    how="left",
    validate="one_to_one"
)

duplicate_info = fully[
    ["listing_id", "duplicate_review_flag", "duplicate_group"]
].copy()

df = df.merge(
    duplicate_info,
    on="listing_id",
    how="left",
    validate="one_to_one"
)

assert len(df) == len(raw)
assert df["scope_decision"].notna().all()

def flag_value(value):
    if pd.isna(value):
        return False
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ["true", "1", "yes", "y"]

df["duplicate_review_flag"] = (
    df["duplicate_review_flag"].apply(flag_value)
)

# ---------------------------------------------------------
# APPLY DOCUMENTED DUPLICATE DECISIONS
# ---------------------------------------------------------

decision_df = pd.DataFrame(duplicate_decisions)

df = df.merge(
    decision_df[
        ["listing_id", "duplicate_status", "duplicate_of",
         "decision", "reason"]
    ],
    on="listing_id",
    how="left",
    validate="one_to_one"
)

df["duplicate_status"] = df["duplicate_status"].fillna("not_flagged")
df["duplicate_of"] = df["duplicate_of"].fillna("")
df["decision"] = df["decision"].fillna("")
df["reason"] = df["reason"].fillna("")

# ---------------------------------------------------------
# DEFINE MUTUALLY EXCLUSIVE DATASET PARTITIONS
# ---------------------------------------------------------

eligible_scope = df["scope_decision"].isin(
    ["include", "include_with_flag"]
)

duplicate_audit_ids = {
    "PRCL171411",
    "TSK248866"
}

duplicate_audit = df[
    df["listing_id"].isin(duplicate_audit_ids)
].copy()

# Included multi-dwelling properties belong in separate analysis.
multi_dwelling = (
    df["property_type_refined"] == "multi_dwelling_property"
)

separate_mask = (
    (df["scope_decision"] == "separate_analysis")
    | (eligible_scope & multi_dwelling)
) & (~df["listing_id"].isin(duplicate_audit_ids))

separate = df[separate_mask].copy()

excluded = df[
    df["scope_decision"] == "exclude"
].copy()

# Main candidate: eligible scope, not multi-dwelling,
# and not held in the duplicate audit.
included = df[
    eligible_scope
    & (~multi_dwelling)
    & (~df["listing_id"].isin(duplicate_audit_ids))
].copy()

duplicate_review = df[
    df["duplicate_review_flag"]
].copy()

# ---------------------------------------------------------
# VALIDATE PARTITIONS
# ---------------------------------------------------------

partition_ids = (
    set(included.listing_id)
    | set(separate.listing_id)
    | set(excluded.listing_id)
    | set(duplicate_audit.listing_id)
)

assert len(partition_ids) == len(df), (
    "Some records are missing from the partitions."
)

assert (
    len(included) + len(separate) +
    len(excluded) + len(duplicate_audit)
    == len(df)
), "Partitions overlap or do not reconcile."

assert included["listing_id"].is_unique
assert separate["listing_id"].is_unique
assert duplicate_audit["listing_id"].is_unique

assert "PRCL171411" not in set(included.listing_id)
assert "TSK248866" not in set(included.listing_id)
assert "PRCL222882" in set(separate.listing_id)
assert "DIP259964" in set(included.listing_id)

assert not (
    included["property_type_refined"] == "multi_dwelling_property"
).any(), "Multi-dwelling properties found in main candidate."

# ---------------------------------------------------------
# SAVE DERIVED DATASETS
# ---------------------------------------------------------

outputs = {
    "houses_analytical_candidate.csv": included,
    "houses_separate_analysis.csv": separate,
    "houses_excluded.csv": excluded,
    "duplicate_review_cases.csv": duplicate_review,
    "duplicate_audit_trail.csv": duplicate_audit,
    "duplicate_resolution_log.csv": decision_df
}

for filename, data in outputs.items():
    data.to_csv(OUT / filename, index=False)

# ---------------------------------------------------------
# VALIDATION REPORT
# ---------------------------------------------------------

report = []

def add(text=""):
    report.append(str(text))

add("=" * 70)
add("REVISED ANALYTICAL DATASET VALIDATION REPORT")
add("=" * 70)

add(f"Raw listings: {len(raw)}")
add(f"Classification records: {len(classes)}")
add(f"Fully classified records: {len(fully)}")
add(f"Merged records: {len(df)}")

add("\nSCOPE DECISIONS")
add(df["scope_decision"].value_counts().to_string())

add("\nFINAL PARTITIONS")
add(f"Main analytical candidate: {len(included)}")
add(f"Separate analysis: {len(separate)}")
add(f"Excluded: {len(excluded)}")
add(f"Duplicate audit only: {len(duplicate_audit)}")
add(f"Total partitioned: {len(included) + len(separate) + len(excluded) + len(duplicate_audit)}")

add("\nPROPERTY TYPES IN MAIN CANDIDATE")
add(included["property_type_refined"].value_counts(
    dropna=False
).to_string())

add("\nPROPERTY TYPES IN SEPARATE ANALYSIS")
add(separate["property_type_refined"].value_counts(
    dropna=False
).to_string())

add("\nDUPLICATE DECISIONS")
add(decision_df[
    ["listing_id", "duplicate_status", "duplicate_of", "decision"]
].to_string(index=False))

add("\nDUPLICATE REVIEW")
add(f"Flagged records: {len(duplicate_review)}")
add(f"Duplicate audit records: {len(duplicate_audit)}")

add("\nMISSING VALUES IN MAIN CANDIDATE")
for column, count in included.isna().sum().items():
    if count:
        percentage = count / len(included) * 100
        add(f"{column}: {count} ({percentage:.2f}%)")

add("\nPRICE CHECKS")
add(f"Missing prices: {included.price.isna().sum()}")
add(f"Non-positive prices: {(included.price.notna() & (included.price <= 0)).sum()}")
add(f"Missing currencies: {included.currency.isna().sum()}")

add("\nCURRENCY DISTRIBUTION")
add(included.currency.value_counts(dropna=False).to_string())

add("\nIMPORTANT PROPERTY VARIABLES")
for column in [
    "city", "suburb", "bedrooms", "bathrooms",
    "land_size", "floor_size", "description",
    "property_features", "image_urls"
]:
    add(f"{column}: {included[column].isna().sum()}")

checks = {
    "Unique raw listing IDs": raw.listing_id.is_unique,
    "Unique classification IDs": classes.listing_id.is_unique,
    "All classifications matched": df.scope_decision.notna().all(),
    "No records lost during merge": len(df) == len(raw),
    "Partitions reconcile": len(partition_ids) == len(df),
    "Unique candidate listing IDs": included.listing_id.is_unique,
    "No multi-dwelling properties in main candidate":
        not multi_dwelling.loc[included.index].any(),
    "Rusape duplicate removed from main candidate":
        "PRCL171411" not in set(included.listing_id),
    "Rusape representative retained separately":
        "PRCL222882" in set(separate.listing_id),
    "Arlington provisional representative retained":
        "DIP259964" in set(included.listing_id),
    "Arlington probable duplicate held in audit":
        "TSK248866" in set(duplicate_audit.listing_id)
}

add("\nVALIDATION RESULTS")
for name, passed in checks.items():
    add(f"{name}: {'PASS' if passed else 'FAIL'}")

assert all(checks.values()), "At least one validation check failed."

add("\nIMPORTANT NOTES")
add("This is a revised analytical candidate, not yet the final cleaned modelling dataset.")
add("Townhouses remain eligible for the main analytical dataset.")
add("Included multi-dwelling properties are held in separate analysis.")
add("PRCL171411 is retained in the duplicate audit, not counted independently.")
add("TSK248866 is held in the duplicate audit pending final verification.")
add("Original raw and classification files have not been modified.")

(OUT / "dataset_validation_report.txt").write_text(
    "\n".join(report),
    encoding="utf-8"
)

# ---------------------------------------------------------
# CLEANING SUMMARY
# ---------------------------------------------------------

summary = pd.DataFrame([
    {"stage": "Raw listings", "records": len(raw)},
    {"stage": "Main analytical candidate", "records": len(included)},
    {"stage": "Separate analysis", "records": len(separate)},
    {"stage": "Excluded", "records": len(excluded)},
    {"stage": "Duplicate audit only", "records": len(duplicate_audit)},
    {"stage": "Duplicate review cases", "records": len(duplicate_review)}
])

summary.to_csv(OUT / "dataset_cleaning_summary.csv", index=False)

print("\n" + "=" * 70)
print("REVISED DATASET CONSTRUCTION COMPLETE")
print("=" * 70)

print("Main analytical candidate:", len(included))
print("Separate analysis:", len(separate))
print("Excluded:", len(excluded))
print("Duplicate audit only:", len(duplicate_audit))
print("Duplicate review cases:", len(duplicate_review))

print("\nVALIDATION:")
for name, passed in checks.items():
    print(f"{name}: {'PASS' if passed else 'FAIL'}")

print("\nOutput files saved in:", OUT)

