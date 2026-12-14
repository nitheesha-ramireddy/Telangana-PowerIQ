"""Linear ML forecasting helpers (leakage-aware: scalers fit on train only)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import Lasso, LinearRegression, Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from poweriq.forecasting.metrics import compute_all_metrics


FEATURE_COLS_DEFAULT = [
    "lag_1",
    "lag_2",
    "lag_3",
    "lag_7",
    "lag_14",
    "lag_21",
    "lag_28",
    "rolling_mean_3",
    "rolling_mean_7",
    "rolling_mean_14",
    "rolling_mean_28",
    "rolling_std_7",
    "rolling_std_14",
    "dow",
    "dow_sin",
    "dow_cos",
    "dom",
    "month",
    "month_sin",
    "month_cos",
    "quarter",
    "doy",
    "doy_sin",
    "doy_cos",
    "is_weekend",
    "time_index",
]


def load_ml_feature_dataset(csv_path: Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    # Normalize types
    df["target_date"] = pd.to_datetime(df["target_date"]).dt.date
    df["forecast_origin_date"] = pd.to_datetime(df["forecast_origin_date"]).dt.date
    # eligible may be True/False strings
    if df["eligible"].dtype == object:
        df["eligible"] = df["eligible"].astype(str).str.lower().map({"true": True, "false": False})
    df["target_actual"] = pd.to_numeric(df["target_actual"], errors="coerce")
    for c in FEATURE_COLS_DEFAULT:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def split_xy(df_split: pd.DataFrame, feature_cols: list[str] | None = None):
    cols = feature_cols or FEATURE_COLS_DEFAULT
    X = df_split[cols].copy()
    y = df_split["target_actual"].copy().astype(float)
    return X, y, cols


def fit_predict_linear(X_train, y_train, X_eval):
    pipe = Pipeline([("scaler", StandardScaler()), ("lr", LinearRegression())])
    pipe.fit(X_train, y_train)
    pred = pipe.predict(X_eval)
    return pipe, pred


def fit_predict_ridge(X_train, y_train, X_eval, alpha: float):
    pipe = Pipeline([("scaler", StandardScaler()), ("ridge", Ridge(alpha=alpha, random_state=42))])
    pipe.fit(X_train, y_train)
    pred = pipe.predict(X_eval)
    return pipe, pred


def fit_predict_lasso(X_train, y_train, X_eval, alpha: float):
    pipe = Pipeline([("scaler", StandardScaler()), ("lasso", Lasso(alpha=alpha, random_state=42, max_iter=10000))])
    pipe.fit(X_train, y_train)
    pred = pipe.predict(X_eval)
    return pipe, pred


def metrics_from_preds(y_true, y_pred) -> dict[str, Any]:
    m = compute_all_metrics(list(y_true), list(y_pred))
    return {
        "MAE": m["MAE"].value,
        "RMSE": m["RMSE"].value,
        "WAPE": m["WAPE"].value,
        "n": m["MAE"].n,
    }

