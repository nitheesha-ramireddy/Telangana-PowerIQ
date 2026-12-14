#!/usr/bin/env python3
"""Example: predict with final Lasso pipeline, rejecting missing required features."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "models" / "forecasting" / "lasso_energy_met_pipeline.joblib"
META_PATH = ROOT / "models" / "forecasting" / "lasso_energy_met_pipeline_metadata.json"


def predict_from_dict(features: dict) -> float:
    meta = json.loads(META_PATH.read_text())
    cols = meta["feature_columns_in_order"]
    # Reject missing/invalid
    missing = [c for c in cols if c not in features or features[c] is None or (isinstance(features[c], float) and pd.isna(features[c]))]
    if missing:
        raise ValueError(f"Missing or invalid required features: {missing}")
    import numpy as np
    X = np.array([[float(features[c]) for c in cols]], dtype=float)
    pipe = joblib.load(MODEL_PATH)
    pred = float(pipe.predict(X)[0])
    return pred


if __name__ == "__main__":
    print("Usage: import and call predict_from_dict({...}) with all required feature keys in order per metadata.")
    print(f"Required features: {json.loads(META_PATH.read_text())['feature_columns_in_order']}")
