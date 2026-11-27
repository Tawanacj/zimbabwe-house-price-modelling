import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import joblib

from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.neural_network import MLPRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

df = pd.read_csv("data/processed/houses_modelling_dataset.csv")

numeric = [
    "bedrooms", "bathrooms", "land_size_model", "floor_size_model",
    "land_size_recovered_flag", "floor_size_recovered_flag"
]

keywords = [
    "has_pool", "has_borehole", "has_solar", "has_garage",
    "has_carport", "has_garden", "has_security", "has_fireplace",
    "has_cottage", "has_staff_quarters", "has_title_deeds",
    "has_renovation"
]

structured = [
    "feature_swimming_pool", "feature_borehole", "feature_solar",
    "feature_garage", "feature_carport", "feature_garden",
    "feature_security", "feature_fireplace", "feature_cottage",
    "feature_air_conditioning", "feature_staff_quarters"
]

numeric += keywords + structured
categorical = ["suburb", "region", "property_type_refined"]

X = df[numeric + categorical].copy()
y = np.log1p(df["price"].astype(float))

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, random_state=42
)

try:
    encoder = OneHotEncoder(
        handle_unknown="ignore", min_frequency=5,
        sparse_output=False
    )
except TypeError:
    encoder = OneHotEncoder(
        handle_unknown="ignore", min_frequency=5,
        sparse=False
    )

preprocessor = ColumnTransformer([
    ("num", Pipeline([
        ("imputer", SimpleImputer(strategy="median", add_indicator=True)),
        ("scale", StandardScaler())
    ]), numeric),
    ("cat", Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encode", encoder)
    ]), categorical)
])

network = Pipeline([
    ("preprocessor", preprocessor),
    ("mlp", MLPRegressor(
        hidden_layer_sizes=(32, 16),
        activation="relu",
        solver="adam",
        alpha=0.1,
        learning_rate_init=0.0005,
        max_iter=500,
        early_stopping=True,
        validation_fraction=0.15,
        n_iter_no_change=25,
        random_state=42
    ))
])

model = TransformedTargetRegressor(
    regressor=network,
    transformer=StandardScaler()
)

print("Training target-standardised neural network...", flush=True)
model.fit(X_train, y_train)

pred_log = model.predict(X_test)
pred_price = np.maximum(0, np.expm1(pred_log))
actual_price = np.expm1(y_test)

mae = mean_absolute_error(actual_price, pred_price)
rmse = np.sqrt(mean_squared_error(actual_price, pred_price))
r2 = r2_score(actual_price, pred_price)

print("\nSTABLE NEURAL NETWORK RESULTS")
print(f"MAE:  ${mae:,.2f}")
print(f"RMSE: ${rmse:,.2f}")
print(f"R²:   {r2:.4f}")

joblib.dump(model, "models/neural_network_stable.joblib")

pd.DataFrame({
    "actual_price_USD": actual_price,
    "predicted_price_USD": pred_price
}).to_csv("reports/neural_network_predictions.csv", index=False)

metrics = pd.read_csv("reports/model_comparison.csv")
metrics = metrics[metrics["model"] != "Neural_Network_MLP"]

metrics = pd.concat([
    metrics,
    pd.DataFrame([{
        "model": "Neural_Network_Standardised",
        "MAE_USD": mae,
        "RMSE_USD": rmse,
        "R2": r2
    }])
], ignore_index=True)

metrics = metrics.sort_values("MAE_USD")
metrics.to_csv("reports/model_comparison.csv", index=False)

print("\nUpdated reports/model_comparison.csv")
print(metrics.to_string(index=False))
