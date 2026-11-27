# Zimbabwe House Price Modelling

## Research question
Which features explain the asking prices of houses for sale in Zimbabwe, and how accurately can a model predict them?

## Overview
This project analyses residential property listings collected from Property.co.zw. It covers data collection, property classification, duplicate review, measurement extraction, feature engineering and machine-learning regression.

## Dataset
- Raw collection: 2,402 unique listings.
- Analytical candidate dataset: 2,363 listings.
- Valid USD-priced modelling records: 2,351.
- The modelling sample is 149 records below the assignment's 2,500-record minimum. This limitation is disclosed in the final report.
- Townhouses and cluster homes are retained as separate residential property types.

## Models
The project compares a Dummy baseline, Random Forest, Extra Trees, Gradient Boosting and a standardised feed-forward neural network.

Best model: Extra Trees
- MAE: USD 97,157.81
- RMSE: USD 209,667.13
- R-squared: 0.5892

See `reports/final_report.md` and `reports/model_comparison.csv` for details.

## Repository structure
- `data/raw/` — collected listings and source review files.
- `data/processed/` — classified, audited and modelling datasets.
- `src/` — data collection, classification, extraction and modelling scripts.
- `models/` — saved trained model.
- `reports/` — model metrics, predictions and final report.
- `images/` — generated charts.

## Reproduction
Create and activate a Python virtual environment, then install dependencies:

```bash
pip install -r requirements.txtRun the modelling scripts from the project root:

    python src/run_modelling_sprint.py
    python src/retrain_mlp_stable.py

## Limitations
Asking prices are not confirmed transaction prices. Some location and measurement fields are missing. Listing photographs were collected but were not used as model inputs. The random test split does not establish geographic or temporal generalisation.

## Data source
[Property.co.zw — Houses for Sale](https://www.property.co.zw/houses-for-sale)

Collection was undertaken for academic analysis with permission as stated by the project author. Use of the source should remain consistent with applicable terms and permission conditions.
