import json
import re
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.dummy import DummyRegressor

warnings.filterwarnings("ignore")

ROOT = Path(".")
DATA = ROOT / "data/processed"
REPORTS = ROOT / "reports"
IMAGES = ROOT / "images"
MODELS = ROOT / "models"

for folder in [DATA, REPORTS, IMAGES, MODELS]:
    folder.mkdir(parents=True, exist_ok=True)

SOURCE = DATA / "houses_analytical_candidate.csv"
AUDIT = DATA / "description_measurement_audit_v4.csv"

print("=" * 70)
print("ZIMBABWE HOUSE PRICE MODELLING - MODELLING SPRINT")
print("=" * 70)

df = pd.read_csv(SOURCE)
audit = pd.read_csv(AUDIT)

# Recover a measurement only when the audit contains exactly one
# distinct eligible value for that listing and measurement type.
def unambiguous_recoveries(audit_df, suggested_type):
    subset = audit_df[
        (audit_df["suggested_type"] == suggested_type)
        & audit_df["value_sqm"].notna()
        & (audit_df["value_sqm"] > 0)
    ]
    result = {}
    for listing_id, group in subset.groupby("listing_id"):
        values = sorted(set(round(float(v), 2) for v in group["value_sqm"]))
        if len(values) == 1:
            result[listing_id] = values[0]
    return result

land_recovery = unambiguous_recoveries(audit, "possible_land_size")
floor_recovery = unambiguous_recoveries(audit, "possible_floor_size")

df["land_size_recovered_sqm"] = np.nan
df["floor_size_recovered_sqm"] = np.nan
df["land_size_recovered_flag"] = 0
df["floor_size_recovered_flag"] = 0

for idx, row in df.iterrows():
    lid = row["listing_id"]

    if pd.isna(row["land_size"]) and lid in land_recovery:
        df.at[idx, "land_size_recovered_sqm"] = land_recovery[lid]
        df.at[idx, "land_size_recovered_flag"] = 1

    if pd.isna(row["floor_size"]) and lid in floor_recovery:
        df.at[idx, "floor_size_recovered_sqm"] = floor_recovery[lid]
        df.at[idx, "floor_size_recovered_flag"] = 1

df["land_size_model"] = df["land_size"].fillna(
    df["land_size_recovered_sqm"]
)
df["floor_size_model"] = df["floor_size"].fillna(
    df["floor_size_recovered_sqm"]
)

# Keep only valid USD asking prices for supervised modelling.
df["price"] = pd.to_numeric(df["price"], errors="coerce")
model_df = df[
    (df["currency"] == "USD")
    & df["price"].notna()
    & (df["price"] > 0)
].copy()

# Numeric predictors.
numeric_features = [
    "bedrooms", "bathrooms", "land_size_model", "floor_size_model",
    "land_size_recovered_flag", "floor_size_recovered_flag"
]

# Categorical predictors.
categorical_features = [
    "suburb", "region", "property_type_refined"
]

# Extract transparent keyword features from descriptions.
keywords = {
    "has_pool": r"\bpool\b|swimming pool",
    "has_borehole": r"\bborehole\b",
    "has_solar": r"\bsolar\b",
    "has_garage": r"\bgarage\b",
    "has_carport": r"\bcarport\b",
    "has_garden": r"\bgarden\b",
    "has_security": r"\bsecurity\b|walled|gated",
    "has_fireplace": r"\bfireplace\b",
    "has_cottage": r"\bcottage\b",
    "has_staff_quarters": r"staff quarters|staff accommodation",
    "has_title_deeds": r"title deeds|clean title",
    "has_renovation": r"renovated|modernised|modernized",
}

for feature, pattern in keywords.items():
    model_df[feature] = (
        model_df["description"].fillna("").str.contains(
            pattern, case=False, regex=True
        ).astype(int)
    )
    numeric_features.append(feature)

# Add structured property-feature flags when available.
def parse_feature_flags(value):
    try:
        parsed = json.loads(value) if isinstance(value, str) else {}
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        return {}

feature_dicts = model_df["property_features"].apply(parse_feature_flags)
for feature in [
    "swimming_pool", "borehole", "solar", "garage", "carport",
    "garden", "security", "fireplace", "cottage",
    "air_conditioning", "staff_quarters"
]:
    col = "feature_" + feature
    model_df[col] = feature_dicts.apply(
        lambda x: int(x.get(feature, 0) == 1)
    )
    numeric_features.append(col)

# Clean categorical fields.
for col in categorical_features:
    model_df[col] = (
        model_df[col].fillna("Unknown").astype(str).str.strip()
        .replace("", "Unknown")
    )

for col in numeric_features:
    model_df[col] = pd.to_numeric(model_df[col], errors="coerce")

# Save a modelling dataset with original fields retained.
model_df.to_csv(DATA / "houses_modelling_dataset.csv", index=False)

X = model_df[numeric_features + categorical_features].copy()
y = np.log1p(model_df["price"].astype(float))

# Fixed split for reproducibility.
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, random_state=42
)

try:
    encoder = OneHotEncoder(
        handle_unknown="ignore",
        min_frequency=5,
        sparse_output=False
    )
except TypeError:
    encoder = OneHotEncoder(
        handle_unknown="ignore",
        min_frequency=5,
        sparse=False
    )

numeric_pipe = Pipeline([
    ("imputer", SimpleImputer(strategy="median", add_indicator=True)),
    ("scaler", StandardScaler())
])

categorical_pipe = Pipeline([
    ("imputer", SimpleImputer(strategy="most_frequent")),
    ("encoder", encoder)
])

preprocessor = ColumnTransformer([
    ("numeric", numeric_pipe, numeric_features),
    ("categorical", categorical_pipe, categorical_features)
])

models = {
    "Dummy_baseline": DummyRegressor(strategy="median"),
    "Random_Forest": RandomForestRegressor(
        n_estimators=250, min_samples_leaf=2,
        random_state=42, n_jobs=-1
    ),
    "Extra_Trees": ExtraTreesRegressor(
        n_estimators=250, min_samples_leaf=2,
        random_state=42, n_jobs=-1
    ),
    "Gradient_Boosting": HistGradientBoostingRegressor(
        max_iter=180, learning_rate=0.06,
        max_leaf_nodes=15, l2_regularization=1.0,
        random_state=42
    ),
    "Neural_Network_MLP": MLPRegressor(
        hidden_layer_sizes=(64, 32),
        activation="relu",
        solver="adam",
        alpha=0.01,
        learning_rate_init=0.001,
        max_iter=250,
        early_stopping=True,
        validation_fraction=0.15,
        n_iter_no_change=15,
        random_state=42
    )
}

results = []
predictions = {}
fitted_models = {}

print("\nDataset:", len(model_df), "priced USD listings")
print("Training rows:", len(X_train))
print("Testing rows:", len(X_test))
print("Features:", len(numeric_features) + len(categorical_features))
print("Unambiguous land recoveries:",
      int(model_df["land_size_recovered_flag"].sum()))
print("Unambiguous floor recoveries:",
      int(model_df["floor_size_recovered_flag"].sum()))

for name, estimator in models.items():
    print(f"\nTraining {name} ...", flush=True)

    pipeline = Pipeline([
        ("preprocessor", preprocessor),
        ("model", estimator)
    ])

    pipeline.fit(X_train, y_train)
    pred_log = pipeline.predict(X_test)
    pred_price = np.maximum(0, np.expm1(pred_log))
    actual_price = np.expm1(y_test)

    mae = mean_absolute_error(actual_price, pred_price)
    rmse = np.sqrt(mean_squared_error(actual_price, pred_price))
    r2 = r2_score(actual_price, pred_price)

    results.append({
        "model": name,
        "MAE_USD": mae,
        "RMSE_USD": rmse,
        "R2": r2
    })

    predictions[name] = pred_price
    fitted_models[name] = pipeline

    print(
        f"{name}: MAE=${mae:,.0f} | "
        f"RMSE=${rmse:,.0f} | R2={r2:.4f}",
        flush=True
    )

metrics = pd.DataFrame(results).sort_values("MAE_USD")
metrics.to_csv(REPORTS / "model_comparison.csv", index=False)

best_name = metrics.iloc[0]["model"]
best_model = fitted_models[best_name]
joblib.dump(best_model, MODELS / "best_house_price_model.joblib")

actual_price = np.expm1(y_test)
prediction_df = pd.DataFrame({
    "actual_price_USD": actual_price.values,
    "predicted_price_USD": predictions[best_name]
})
prediction_df.to_csv(REPORTS / "best_model_test_predictions.csv", index=False)

# Model comparison plot.
plt.figure(figsize=(10, 6))
plt.bar(metrics["model"], metrics["MAE_USD"])
plt.ylabel("Mean Absolute Error (USD)")
plt.title("House Price Model Comparison - Test MAE")
plt.xticks(rotation=20, ha="right")
plt.tight_layout()
plt.savefig(IMAGES / "model_comparison_mae.png", dpi=160)
plt.close()

# Actual versus predicted plot.
plt.figure(figsize=(7, 7))
plt.scatter(actual_price, predictions[best_name], alpha=0.55)
limit = max(float(actual_price.max()), float(predictions[best_name].max()))
plt.plot([0, limit], [0, limit], linestyle="--")
plt.xlabel("Actual asking price (USD)")
plt.ylabel("Predicted asking price (USD)")
plt.title(f"Actual vs Predicted: {best_name}")
plt.tight_layout()
plt.savefig(IMAGES / "actual_vs_predicted.png", dpi=160)
plt.close()

# Dataset overview plots.
plt.figure(figsize=(9, 5))
plt.hist(model_df["price"], bins=40)
plt.xlabel("Asking price (USD)")
plt.ylabel("Number of listings")
plt.title("Distribution of Zimbabwe House Asking Prices")
plt.tight_layout()
plt.savefig(IMAGES / "price_distribution.png", dpi=160)
plt.close()

print("\n" + "=" * 70)
print("MODEL COMPARISON")
print("=" * 70)
print(metrics.to_string(index=False))
print("\nBest model:", best_name)
print("Saved modelling dataset:", DATA / "houses_modelling_dataset.csv")
print("Saved metrics:", REPORTS / "model_comparison.csv")
print("Saved model:", MODELS / "best_house_price_model.joblib")
print("Saved plots in:", IMAGES)
print("\nMODELLING SPRINT COMPLETE")
