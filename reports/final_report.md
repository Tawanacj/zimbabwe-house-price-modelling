# Zimbabwe House Price Modelling — Final Report

## 1. Research question

Which features explain the asking prices of houses for sale in Zimbabwe, and how accurately can a model predict them?

## 2. Data collection

Data was collected from Property.co.zw. The raw collection contains 2,402 unique listings. After property-type classification, scope review and duplicate checks, the analytical candidate dataset contains 2,363 listings. Of these, 2,351 have valid USD asking prices and were used for supervised modelling.

The available modelling sample is 149 records below the assignment's minimum target of 2,500. This shortfall is disclosed transparently.

The analytical scope includes standalone houses, townhouses and cluster homes as distinct residential property types, alongside selected atypical and incomplete residential listings.

## 3. Data preparation and feature engineering

Preparation included duplicate review, property-type classification, price validation, measurement extraction from descriptions and construction of an analytical dataset.

Features include bedrooms, bathrooms, land area, floor area, suburb, region, property type, and indicators derived from listing descriptions and structured property features. These indicators cover amenities such as pools, boreholes, solar systems, garages, carports, gardens, security, cottages and staff quarters.

The version 4 measurement audit identified 2,314 measurement mentions across 1,643 listings. Of these, 1,456 were possible land-size mentions, 244 possible floor-size mentions and 614 ambiguous mentions requiring review. The modelling pipeline recovered 1,285 unambiguous land-size values. It recovered no additional floor-size values using the unique-value rule.

Missing values were not automatically treated as zero. Listings without valid USD asking prices were excluded from supervised price modelling.

## 4. Modelling methodology

The target was asking price in USD. A log1p transformation was used during model training, and predictions were transformed back to USD for evaluation.

An 80/20 random train-test split was used with random state 42:
- Training records: 1,880
- Test records: 471

The models compared were:
- Dummy regression baseline
- Random Forest
- Extra Trees
- Gradient Boosting
- Standardised feed-forward neural network using scikit-learn MLPRegressor

Performance was evaluated using mean absolute error (MAE), root mean squared error (RMSE) and R-squared.

## 5. Results

| Model | MAE (USD) | RMSE (USD) | R-squared |
|---|---:|---:|---:|
| Extra Trees | 97,157.81 | 209,667.13 | 0.5892 |
| Random Forest | 100,085.67 | 212,429.70 | 0.5783 |
| Gradient Boosting | 103,744.46 | 223,130.06 | 0.5348 |
| Standardised Neural Network | 118,313.18 | 240,499.36 | 0.4595 |
| Dummy baseline | 188,101.70 | 341,081.42 | -0.0871 |

Extra Trees achieved the best performance. Its MAE was approximately USD 97,158 and its R-squared was 0.5892. This means it explained approximately 58.9% of the variation in asking prices in the held-out test set.

The neural network performed less well than the tree-based models but better than the dummy baseline. The results suggest that ensemble tree methods were better suited to this dataset and feature representation.

## 6. Limitations

1. The analytical dataset contains 2,363 records and the priced modelling sample contains 2,351, below the required 2,500.
2. Asking prices are advertised prices, not verified transaction prices.
3. Many listings have missing location and property measurement information.
4. Description-derived keyword features may miss context or contain classification errors.
5. Listing photographs were collected but were not used as model inputs. This implementation is not an image-based multimodal model.
6. A random split may place similar properties in both training and test sets. Geographic or time-based validation would provide a stronger test of generalisation.
7. Large price variation and high-value properties contribute to substantial prediction errors.
8. Predictive associations do not establish causal relationships.

## 7. Conclusion

The project developed a data preparation and regression workflow for Zimbabwean residential asking prices. Extra Trees performed best, with an MAE of approximately USD 97,158 and R-squared of 0.5892 on the held-out test data.

The results show that property and location features contain useful predictive information, but prediction errors remain substantial. A larger dataset, more complete measurements, geographic validation, feature-importance analysis and future image-based modelling could improve the work.
