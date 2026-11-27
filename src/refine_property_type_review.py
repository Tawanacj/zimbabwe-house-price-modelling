from pathlib import Path
import pandas as pd

SOURCE = Path("data/raw/property_type_review.csv")
OUTPUT = Path("data/raw/property_type_review_refined.csv")

if OUTPUT.exists():
    raise SystemExit(f"STOP: {OUTPUT} already exists. Not overwriting.")

df = pd.read_csv(SOURCE, dtype={"listing_id": str}, low_memory=False)

review = df[df["property_type"] == "REVIEW_REQUIRED"].copy()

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
        "THRE250395", "RWS259613", "PRY255636", "IPPR258712",
        "MCT257845"
    ],
    "multi_dwelling_property": [
        "CLRP256572", "PGP258469", "CDEL234758",
        "FAC253626", "GAT256875", "RED260130",
        "RWS253779", "PRCL247564", "GAT251258",
        "CLRP252778", "RWS248097"
    ],
    "residential_development": [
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
        "KWRZ258896", "P21251282", "RVT240457"
    ],
    "apartment_block": [
        "SEF257230"
    ],
    "rural_farm_with_residence": [
        "SBRE240389"
    ],
    "manual_verification": [
        "GNRE240879"
    ]
}

classification = {}
for property_type, ids in groups.items():
    for listing_id in ids:
        if listing_id in classification:
            raise SystemExit(f"Duplicate classification: {listing_id}")
        classification[listing_id] = property_type

expected = set(review["listing_id"].dropna())
classified = set(classification)

if len(review) != 76:
    raise SystemExit(f"Expected 76 unresolved records; found {len(review)}.")

if expected != classified:
    print("Missing classifications:", sorted(expected - classified))
    print("Unexpected IDs:", sorted(classified - expected))
    raise SystemExit("STOP: Classification IDs do not match the 76 unresolved records.")

scope = {
    "standalone_house": ("include", "complete", "standard residential use"),
    "atypical_residential": (
        "include_with_flag", "complete_or_unknown",
        "additional accommodation, rental use, large land or commercial potential"
    ),
    "multi_dwelling_property": (
        "separate_analysis", "complete_or_unknown",
        "multiple independent residential dwellings"
    ),
    "residential_development": (
        "separate_analysis", "mixed_or_incomplete",
        "entire multi-unit residential development"
    ),
    "townhouse": ("include", "complete", "individual townhouse or semi-detached unit"),
    "incomplete_house": (
        "include_with_flag", "incomplete", "house under construction or unfinished"
    ),
    "commercial_property": (
        "exclude", "not_applicable", "commercial premises"
    ),
    "apartment_block": (
        "exclude", "not_applicable", "multi-unit apartment building"
    ),
    "rural_farm_with_residence": (
        "separate_analysis", "complete_or_unknown", "farm with residential buildings"
    ),
    "manual_verification": (
        "manual_review", "unknown", "property use requires verification"
    )
}

review["property_type_refined"] = review["listing_id"].map(classification)
review["scope_decision"] = review["property_type_refined"].map(
    lambda x: scope[x][0]
)
review["construction_status"] = review["property_type_refined"].map(
    lambda x: scope[x][1]
)
review["special_use"] = review["property_type_refined"].map(
    lambda x: scope[x][2]
)

review["review_note_refined"] = ""

notes = {
    "RWS259829": "Residential house with commercial potential.",
    "GAT256179": "Entire cluster development, not an individual cluster home.",
    "OAS212662": "Individual semi-detached townhouse unit in a larger complex.",
    "CLRP256572": "Two independent freestanding houses on one stand.",
    "MT plsnt 00008": "Incomplete house; malformed listing ID needs verification.",
    "RWS259911": "Existing house on large strategic property with redevelopment potential.",
    "PGP258469": "Main house with cottage, bedsitter and staff quarters.",
    "KWRZ258896": "Office/commercial premises; exclude from core residential model.",
    "CDEL234758": "Two self-contained residential units; description and structured price conflict.",
    "PCXN251953": "Unfinished house at ring-beam stage.",
    "FAC253626": "Main residence and cottage; currently student accommodation.",
    "GAT256875": "Main house and cottage; student accommodation use.",
    "BRE233248": "Proposed double-storey house under construction.",
    "GAT251127": "House with multiple outside rental rooms.",
    "RED260130": "Multiple dwellings on one property; not one townhouse.",
    "P21251282": "Commercial office property; exclude.",
    "RWS214494": "Entire cluster development with partly completed units and vacant stands.",
    "SEF254612": "Large residential property with substantial redevelopment potential.",
    "SEF257230": "Apartment block of 14 units; exclude.",
    "RWS253779": "Partitioned/multi-unit residence; structured and described prices conflict.",
    "TWP247448": "Inspect full listing; residential details are limited.",
    "RRT254395": "Individual townhouse unit; retain as a distinct property type.",
    "LEG255306": "Incomplete house; foundation and slab works described.",
    "IPPR244439": "Verify current residential use and commercial zoning.",
    "RWS231781": "Incomplete shell; window and door frames absent.",
    "RWS253926": "Boarding-house use; structured and described prices conflict.",
    "GAT245263": "Residential property with commercial potential; price conflict.",
    "PRCL247564": "Two houses on one property with possible lodge/event use.",
    "GAT251258": "Main house plus three self-contained cottages.",
    "CLRP252778": "Two independent freestanding houses on one stand.",
    "MCT257845": "Verify whether property remains primarily residential despite commercial zoning.",
    "GNRE240879": "Verify whether property is currently residential or commercial.",
    "RVT240457": "Primarily strategic development land; exclude from house model.",
    "SBRE240389": "Farm with multiple cottages and agricultural infrastructure; analyse separately."
}

for listing_id, note in notes.items():
    review.loc[
        review["listing_id"] == listing_id, "review_note_refined"
    ] = note

price_notes = {
    "CDEL234758": "Structured USD 65,000; description says current asking USD 60,000.",
    "RWS253779": "Structured USD 70,000; description says asking USD 65,000.",
    "RWS253926": "Structured USD 50,000; description says asking USD 60,000.",
    "GAT245263": "Structured USD 450,000; description says asking USD 500,000."
}

for listing_id, note in price_notes.items():
    current = review.loc[
        review["listing_id"] == listing_id, "review_note_refined"
    ]
    review.loc[
        review["listing_id"] == listing_id, "review_note_refined"
    ] = current.where(current != "", "") + " " + note

review.to_csv(OUTPUT, index=False)

print("=" * 65)
print("REFINED PROPERTY-TYPE REVIEW CREATED")
print("=" * 65)
print("File:", OUTPUT)
print("Records:", len(review))
print("Unique IDs:", review["listing_id"].nunique())

print("\nPROPERTY TYPE COUNTS:")
print(review["property_type_refined"].value_counts().to_string())

print("\nSCOPE DECISION COUNTS:")
print(review["scope_decision"].value_counts().to_string())

print("\nPRICE CONFLICTS FLAGGED:", len(price_notes))
print("\nOriginal audit and main dataset were not modified.")
