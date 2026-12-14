#!/usr/bin/env python3
"""Train and save the final Lasso forecasting pipeline (alpha=0.001) on train split."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
from sklearn.linear_model import Lasso
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from poweriq.forecasting.ml_models import FEATURE_COLS_DEFAULT, load_ml_feature_dataset


ROOT = Path(__file__).resolve().parents[1]
ML_DIR = ROOT / "reports" / "forecasting" / "ml"
MODEL_DIR = ROOT / "models" / "forecasting"
MODEL_DIR.mkdir(parents=True, exist_ok=True)


def main() -> int:
    df = load_ml_feature_dataset(ML_DIR / "feature_dataset.csv")
    df_elig = df[df["eligible"] == True].copy()  # noqa: E712
    train_df = df_elig[df_elig["split"] == "train"].sort_values("target_date").reset_index(drop=True)

    X_train = train_df[FEATURE_COLS_DEFAULT].values
    y_train = train_df["target_actual"].values.astype(float)

    pipe = Pipeline([("scaler", StandardScaler()), ("lasso", Lasso(alpha=0.001, random_state=42, max_iter=20000))])
    pipe.fit(X_train, y_train)

    model_path = MODEL_DIR / "lasso_energy_met_pipeline.joblib"
    joblib.dump(pipe, model_path)

    meta = {
        "model_type": "Lasso (sklearn Pipeline: StandardScaler + Lasso)",
        "alpha": 0.001,
        "target": "energy_met (MU), one-day-ahead",
        "feature_columns_in_order": FEATURE_COLS_DEFAULT,
        "training_split": {"name": "train", "start": "2020-01-01", "end": "2023-12-31", "n_rows": int(len(train_df))},
        "validation_split_used_for_selection": {"name": "validation", "start": "2024-01-01", "end": "2025-12-31"},
        "test_split": {"name": "test", "start": "2026-01-01", "end": "2026-12-10"},
        "fitted_on": datetime.now(timezone.utc).isoformat(),
        "notes": "Scaler fitted on training data only. Missing/invalid required features must be rejected by caller (no imputation).",
        "artifact_path": str(model_path.relative_to(ROOT)),
    }
    (MODEL_DIR / "lasso_energy_met_pipeline_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps({"model": str(model_path), "metadata": str(MODEL_DIR / "lasso_energy_met_pipeline_metadata.json")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
