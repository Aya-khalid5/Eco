"""
churn_core.py
=============
Prediction logic for the app. No Streamlit imports, so it can be tested on its own.

The feature engineering below is the notebook's, expression for expression:

    df['Purchase_Frequency']   = Total_Purchases / Membership_Years.replace(0, nan)
    df['Service_Contact_Rate'] = Customer_Service_Calls / Total_Purchases.replace(0, nan)

The model is the notebook's `rf_model` (fitted preprocessing + RandomForestClassifier),
loaded unchanged from artifacts/rf_model.joblib.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
ARTIFACTS = ROOT / "artifacts"
DATA = ROOT / "data"

# Decision threshold used by the notebook (`rf_model.predict` -> 0.5 on predict_proba).
DECISION_THRESHOLD = 0.5


@lru_cache(maxsize=1)
def load_model():
    return joblib.load(ARTIFACTS / "rf_model.joblib")


@lru_cache(maxsize=1)
def load_meta() -> dict:
    return json.loads((ARTIFACTS / "model_meta.json").read_text())


def make_features(raw: pd.DataFrame, feature_order: list[str] | None = None) -> pd.DataFrame:
    """Raw customer columns -> the exact feature frame the notebook's X_train/X_test has."""
    if feature_order is None:
        feature_order = load_meta()["feature_order"]
    X = raw.copy()
    X["Purchase_Frequency"] = X["Total_Purchases"] / X["Membership_Years"].replace(0, np.nan)
    X["Service_Contact_Rate"] = X["Customer_Service_Calls"] / X["Total_Purchases"].replace(0, np.nan)
    return X[feature_order]


def predict_customer(values: dict) -> dict:
    """Score one customer. `values` holds the raw columns listed in meta['raw_features']."""
    meta = load_meta()
    raw = pd.DataFrame([{k: values[k] for k in meta["raw_features"]}])
    X = make_features(raw, meta["feature_order"])
    model = load_model()
    proba = float(model.predict_proba(X)[0, 1])
    label = int(model.predict(X)[0])
    return {"probability": proba, "label": label, "features": X}


def risk_band(p: float) -> tuple[str, str]:
    """Presentation-only wording for the probability (the model's own decision is p >= 0.5)."""
    if p < 0.30:
        return "Low risk", "low"
    if p < DECISION_THRESHOLD:
        return "Moderate risk", "mid"
    if p < 0.75:
        return "High risk", "high"
    return "Very high risk", "high"


@lru_cache(maxsize=1)
def load_customers() -> pd.DataFrame:
    """The notebook's own final dataset (cleaned + engineered), written by its last cell."""
    return pd.read_csv(DATA / "customer_churn.csv")


# ----------------------------------------------------------------------------------------
# Descriptive tables for the Insights page (computed from the notebook's final dataset)
# ----------------------------------------------------------------------------------------
GAP_FEATURES = {
    "Login_Frequency": "Login frequency",
    "Email_Open_Rate": "Email open rate",
    "Session_Duration_Avg": "Session duration",
    "Total_Purchases": "Total purchases",
    "Discount_Usage_Rate": "Discount usage",
    "Cart_Abandonment_Rate": "Cart abandonment",
    "Days_Since_Last_Purchase": "Days since purchase",
    "Customer_Service_Calls": "Service calls",
}


def _band(df, col, bins, labels):
    g = df.groupby(pd.cut(df[col], bins=bins, labels=labels), observed=True)["Churned"].agg(["mean", "size"])
    return {"labels": list(g.index.astype(str)), "rates": (g["mean"] * 100).tolist(), "counts": g["size"].astype(int).tolist()}


def insight_tables(df: pd.DataFrame) -> dict:
    avg = float(df["Churned"].mean() * 100)
    cart = _band(df, "Cart_Abandonment_Rate", [0, 40, 55, 70, 85, 1000], ["≤40", "40–55", "55–70", "70–85", "85+"])
    calls = _band(df, "Customer_Service_Calls", [-1, 2, 3, 4, 5, 6, 1000], ["0–2", "3", "4", "5", "6", "7+"])
    order = ["Teenager", "Young Adult", "Adult", "Middle Aged", "Older Adult"]
    g = df.groupby("Age_Group", observed=True)["Churned"].agg(["mean", "size"]).reindex(order)
    age = {"labels": ["Teen", "Young adult", "Adult", "Middle aged", "Older adult"],
           "rates": (g["mean"] * 100).tolist(), "counts": g["size"].astype(int).tolist()}
    means = df.groupby("Churned")[list(GAP_FEATURES)].mean()
    gap = {"labels": list(GAP_FEATURES.values()),
           "pct": ((means.loc[1] / means.loc[0] - 1) * 100).tolist()}
    return {"avg_churn": avg, "n": int(len(df)), "cart": cart, "calls": calls, "age": age, "gap": gap,
            "avg_ltv": float(df["Lifetime_Value"].mean()), "means_by_churn": means}
