from pathlib import Path
import pandas as pd

SOURCE = Path("data/raw/houses_raw.csv")
OUTPUT = Path("data/raw/property_type_review.csv")

if OUTPUT.exists():
    raise SystemExit(
        f"STOP: {OUTPUT} already exists. It will not be overwritten."
    )

# Each group contains listing IDs from the manual review.
groups = {
    "standalone_house": [
        "RWS256993", "PCXN257542", "RWS258216", "RWS256291",
        "RWS258876", "RRT247859", "SEF256687", "GAT259522",
        "RWS259783", "PGP258378", "RWS241684", "SBY247481",
        "SEF258631", "RWS256750", "RRT241654", "CAC258901",
        "XDS259221", "GAT252990", "THRE252917", "RWS259614",
        "RRT259766", "PFIX255812", "FAC252906", "RWS260267"
    ],

    "atypical_residential": [
        "RWS259829", "CLRP259291", "RWS259911", "KNP177539",
        "RWS258256", "GAT251127", "SEF254612", "IHRE256859",
        "SEF254742", "TWP247448", "GAT249822", "PGP245182",
        "IPPR244439", "PRCL247813", "ZMR240256", "RWS253926",
        "RRT245812", "GAT245263", "RRT248128", "PGP258552",
        "THRE250395", "RWS259613", "PRY255636", "IPPR258712"
    ],

    "multi_dwelling": [
        "CLRP256572", "PGP258469", "CDEL234758",
        "FAC253626", "GAT256875", "RED260130",
        "RWS253779", "PRCL247564", "GAT251258",
        "CLRP252778", "RWS248097"
    ],

    "development": [
        "GAT256179", "RWS214494", "HOS256727"
    ],

    "townhouse": [
        "OAS212662", "RRT254395"
    ],

    "incomplete_house": [
        "MT plsnt 00008", "PCXN251953", "BRE233248",
        "LEG255306", "RWS231781"
    ],

    "commercial_property": [
        "KWRZ258896", "P21251282", "SEF257230", "RVT240457"
    ],

    "rural_farm_with_residence": [
        "SBRE240389"
    ],

    "manual_verification": [
        "GNRE240879"
    ]
}

# Classification descriptions and initial scope decisions.
decisions = {
    "standalone_house": (
        "include",
        "complete",
        "standard residential use"
    ),
    "atypical_residential": (
        "include_with_flag",
        "complete_or_unknown",
        "additional accommodation, large land, rental or commercial potential"
    ),
    "multi_dwelling": (
        "separate_analysis",
        "complete_or_unknown",
        "multiple independent residential units or dwellings"
    ),
    "development": (
        "separate_analysis",
        "mixed_or_incomplete",
        "whole residential development rather than one individual home"
    ),
    "townhouse": (
        "include",
        "complete",
        "individual townhouse or semi-detached residential unit"
    ),
    "incomplete_house": (
        "include_with_flag",
        "incomplete",
        "construction not yet complete"
    ),
    "commercial_property": (
        "exclude",
        "not_applicable",
        "commercial premises rather than a conventional residence"
    ),
    "rural_farm_with_residence": (
        "separate_analysis",
        "complete_or_unknown",
        "farm property with residential buildings"
    ),
    "manual_verification": (
        "manual_review",
        "unknown",
        "description requires further verification"
    )
}

classification = {}

for property_type, listing_ids in groups.items():
    for listing_id in listing_ids:
        if listing_id in classification:
            raise SystemExit(f"Duplicate classification: {listing_id}")
        classification[listing_id] = property_type

df = pd.read_csv(SOURCE, dtype={"listing_id": str}, low_memory=False)

if df["listing_id"].duplicated().any():
    raise SystemExit("STOP: Duplicate listing IDs found in source dataset.")

missing_columns = [
    col for col in ["listing_id", "title", "description", "price", "currency"]
    if col not in df.columns
]
if missing_columns:
    raise SystemExit(f"STOP: Missing expected columns: {missing_columns}")

if len(classification) != 76:
    raise SystemExit(
        f"STOP: Expected 76 classifications, found {len(classification)}."
    )

review = df[df["listing_id"].isin(classification)].copy()

missing_ids = sorted(set(classification) - set(review["listing_id"]))
if missing_ids:
    raise SystemExit(f"STOP: Listing IDs not found: {missing_ids}")

review["property_type"] = review["listing_id"].map(classification)

review["scope_decision"] = review["property_type"].map(
    lambda x: decisions[x][0]
)
review["construction_status"] = review["property_type"].map(
    lambda x: decisions[x][1]
)
review["special_use"] = review["property_type"].map(
    lambda x: decisions[x][2]
)

review["review_note"] = ""

# Record known issues without changing source prices or other original fields.
price_conflicts = {
    "CDEL234758": "Structured price USD 65,000; description says current asking price USD 60,000. Verify.",
    "RWS253779": "Structured price USD 70,000; description says asking price USD 65,000. Verify.",
    "RWS253926": "Structured price USD 50,000; description says asking price USD 60,000. Verify.",
    "GAT245263": "Structured price USD 450,000; description says asking price USD 500,000. Verify."
}

for listing_id, note in price_conflicts.items():
    review.loc[
        review["listing_id"] == listing_id, "review_note"
    ] = note

review.loc[
    review["listing_id"] == "MT plsnt 00008", "review_note"
] = "Malformed listing ID in source; verify against original listing."

review.loc[
    review["listing_id"] == "GNRE240879", "review_note"
] = "Verify whether the property is currently residential or commercial."

review.loc[
    review["listing_id"] == "TWP247448", "review_note"
] = "Inspect full listing: large land parcel and development potential; residential details limited."

review.loc[
    review["listing_id"] == "MCT257845", "review_note"
] = "Verify whether the property remains primarily residential despite commercial zoning."

review.loc[
    review["listing_id"] == "IPPR244439", "review_note"
] = "Verify current residential use and commercial zoning."

review.loc[
    review["listing_id"] == "RWS259613", "review_note"
] = "Cottage-style dwelling; retain as residential pending confirmation of subtype."

review.loc[
    review["listing_id"] == "SBRE240389", "review_note"
] = "Farm with multiple cottages and agricultural infrastructure; analyse separately from ordinary houses."

review.loc[
    review["listing_id"] == "RWS259829", "review_note"
] = "Residential house with commercial potential; retain with special-use flag."

review.loc[
    review["listing_id"] == "CLRP259291", "review_note"
] = "Residential home in an area with commercial/investment potential."

review.loc[
    review["listing_id"] == "RWS259911", "review_note"
] = "Existing residential house on large strategic property; retain with development-potential flag."

review.loc[
    review["listing_id"] == "GAT256179", "review_note"
] = "Entire cluster development with completed and unfinished units; not an individual cluster home."

review.loc[
    review["listing_id"] == "RWS214494", "review_note"
] = "Entire cluster development with vacant stands and partly completed units."

review.loc[
    review["listing_id"] == "HOS256727", "review_note"
] = "Six-unit residential development; not one individual townhouse."

review.loc[
    review["listing_id"] == "OAS212662", "review_note"
] = "Individual semi-detached townhouse unit in a larger complex."

review.loc[
    review["listing_id"] == "RRT254395", "review_note"
] = "Individual townhouse unit; retain as a distinct property type."

# Put the review fields at the end; preserve all original columns.
review.to_csv(OUTPUT, index=False)

print("=" * 65)
print("PROPERTY TYPE REVIEW FILE CREATED")
print("=" * 65)
print("Output:", OUTPUT)
print("Records:", len(review))
print("Unique listing IDs:", review["listing_id"].nunique())
print("\nPROPERTY TYPE COUNTS:")
print(review["property_type"].value_counts().to_string())
print("\nSCOPE DECISION COUNTS:")
print(review["scope_decision"].value_counts().to_string())
print("\nPRICE CONFLICTS FLAGGED:", len(price_conflicts))
print("\nOriginal dataset was not modified.")
