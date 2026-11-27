# Data Dictionary — Zimbabwe House Price Modelling

## 1. Raw listing dataset

Source: Property.co.zw houses-for-sale listings.

| Field | Description |
|---|---|
| listing_id | Unique listing identifier |
| title | Advertised property title |
| price | Asking price |
| currency | Original listing currency |
| city | Standardised city |
| suburb | Suburb or neighbourhood |
| region | Geographic region |
| country | Country |
| bedrooms | Number of bedrooms |
| bathrooms | Number of bathrooms |
| land_size | Advertised land area |
| land_size_unit | Unit used for land area |
| floor_size | Advertised building floor area |
| floor_size_unit | Unit used for floor area |
| date_posted | Listing publication date |
| description | Full listing description |
| listing_url | Original listing URL |
| image_urls | URLs of listing photographs |
| image_files | Locally collected photograph filenames |
| property_features | Structured property features |
| seller | Advertiser or estate agent |
| collection_date | Date the listing was collected |
| city_original | Original city value before standardisation |
| land_size_original | Original land-size text |
| floor_size_original | Original floor-size text |
| city_source | Source used to determine city |
| candidate_decision | Initial analytical inclusion decision |
| review_note | Notes from data review |

## 2. Analytical classification and quality-control fields

| Field | Description |
|---|---|
| property_type_refined | Refined property classification |
| scope_decision | Decision on whether the listing falls within project scope |
| review_reason | Reason for manual review |
| review_note_refined | Additional classification review notes |
| scope_review_flag | Indicates whether scope review is required |
| duplicate_review_flag | Indicates whether duplicate review is required |
| duplicate_group | Identifier grouping potentially duplicated listings |
| duplicate_status | Duplicate review outcome |
| duplicate_of | Listing identifier of the retained or related record |
| decision | Final analytical decision |
| reason | Explanation for the final decision |

## 3. Engineered modelling fields

| Field | Description |
|---|---|
| land_size_recovered_sqm | Land area recovered from listing descriptions, in square metres |
| floor_size_recovered_sqm | Floor area recovered from listing descriptions, in square metres |
| land_size_recovered_flag | Indicates recovered land-size information |
| floor_size_recovered_flag | Indicates recovered floor-size information |
| land_size_model | Land-size value used by the model |
| floor_size_model | Floor-size value used by the model |
| has_pool | Description-derived swimming-pool indicator |
| has_borehole | Description-derived borehole indicator |
| has_solar | Description-derived solar indicator |
| has_garage | Description-derived garage indicator |
| has_carport | Description-derived carport indicator |
| has_garden | Description-derived garden indicator |
| has_security | Description-derived security indicator |
| has_fireplace | Description-derived fireplace indicator |
| has_cottage | Description-derived cottage indicator |
| has_staff_quarters | Description-derived staff-quarters indicator |
| has_title_deeds | Description-derived title-deeds indicator |
| has_renovation | Description-derived renovation indicator |
| feature_swimming_pool | Structured swimming-pool feature indicator |
| feature_borehole | Structured borehole feature indicator |
| feature_solar | Structured solar feature indicator |
| feature_garage | Structured garage feature indicator |
| feature_carport | Structured carport feature indicator |
| feature_garden | Structured garden feature indicator |
| feature_security | Structured security feature indicator |
| feature_fireplace | Structured fireplace feature indicator |
| feature_cottage | Structured cottage feature indicator |
| feature_air_conditioning | Structured air-conditioning feature indicator |
| feature_staff_quarters | Structured staff-quarters feature indicator |

## 4. Units and missing values

- Asking prices used for modelling are standardised to USD.
- Recovered land and floor measurements are expressed in square metres.
- Missing values represent information not supplied or not reliably recoverable from the listing.
- Binary feature indicators represent the presence or absence of an identified feature.
- Description-derived measurements and features are rule-based estimates and may require manual verification.

## 5. Analytical scope

Standalone houses, townhouses and cluster homes are treated as residential property types. Listings outside the defined residential scope, including land-only and commercial listings, are reviewed separately or excluded from the main modelling dataset.
