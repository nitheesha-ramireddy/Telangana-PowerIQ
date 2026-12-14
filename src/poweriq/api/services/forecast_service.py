"""Forecast service: loads Phase 8 Lasso pipeline and generates next-day forecasts."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from poweriq.forecasting.data import load_energy_met_state_series
from poweriq.forecasting.features import build_features_for_prediction
from poweriq.storage.db import SessionLocal, get_engine


@dataclass
class ForecastResult:
    forecast_date: date
    forecast_origin_date: date
    predicted_value_mu: float
    unit: str
    model_name: str
    model_version_or_config: str
    forecast_horizon: str
    data_availability_note: str


class ForecastService:
    def __init__(self, repo_root: Path | None = None):
        if repo_root is None:
            # assume src/poweriq/api/services/forecast_service.py -> repo root is 4 levels up
            repo_root = Path(__file__).resolve().parents[4]
        self.repo_root = repo_root
        self.model_path = repo_root / "models" / "forecasting" / "lasso_energy_met_pipeline.joblib"
        self.meta_path = repo_root / "models" / "forecasting" / "lasso_energy_met_pipeline_metadata.json"
        self._pipe = None
        self._meta = None

    def _load_model(self):
        if self._pipe is None:
            if not self.model_path.exists():
                raise FileNotFoundError(f"Model artifact not found: {self.model_path.name}")
            self._pipe = joblib.load(self.model_path)
        if self._meta is None:
            if not self.meta_path.exists():
                raise FileNotFoundError(f"Model metadata not found: {self.meta_path.name}")
            self._meta = json.loads(self.meta_path.read_text(encoding="utf-8"))
        return self._pipe, self._meta

    def health(self) -> dict[str, Any]:
        try:
            _, meta = self._load_model()
            return {
                "status": "ok",
                "model_loaded": True,
                "model_name": meta.get("model_type", "unknown"),
                "target_metric": "energy_met",
                "target_unit": "MU",
            }
        except Exception as e:
            return {
                "status": "degraded",
                "model_loaded": False,
                "model_name": None,
                "target_metric": "energy_met",
                "target_unit": "MU",
                "error": str(e)[:200],
            }

    def model_info(self) -> dict[str, Any]:
        _, meta = self._load_model()
        return {
            "model_family": "ML (linear)",
            "algorithm": meta.get("model_type", "Lasso Pipeline"),
            "selected_alpha": meta.get("alpha", 0.001),
            "target_metric": "energy_met",
            "target_unit": "MU",
            "training_date_range": meta.get("training_split", {}),
            "feature_count": len(meta.get("feature_columns_in_order", [])),
            "forecast_horizon": meta.get("target", "one-day-ahead"),
            "evaluation_metrics_note": "See research/forecasting/PHASE_7_2_LINEAR_MODELS.md and PHASE_8_ROBUSTNESS_AND_FINALIZATION.md for historical evaluation metrics (not live predictions).",
            "metadata": meta,
        }

    def forecast_latest(self) -> ForecastResult:
        pipe, meta = self._load_model()
        engine = get_engine()
        session = SessionLocal(bind=engine)
        try:
            points = load_energy_met_state_series(session)
        finally:
            session.close()
        if not points:
            raise ValueError("No energy_met observations found in database")
        obs = {p.observation_date: p.value for p in points}
        max_obs_date = max(obs.keys())
        target_date = max_obs_date + timedelta(days=1)
        try:
            built = build_features_for_prediction(obs, target_date)
        except ValueError as e:
            raise ValueError(f"Cannot build features for target {target_date.isoformat()}: {e}") from e
        features = built["features"]
        # validate feature order/names against metadata
        expected_cols = meta.get("feature_columns_in_order", [])
        missing = [c for c in expected_cols if c not in features]
        if missing:
            raise ValueError(f"Missing features vs model metadata: {missing}")
        X = np.array([[float(features[c]) for c in expected_cols]], dtype=float)
        pred = float(pipe.predict(X)[0])
        if not np.isfinite(pred):
            raise ValueError("Model produced non-finite prediction")
        return ForecastResult(
            forecast_date=target_date,
            forecast_origin_date=built["forecast_origin_date"],
            predicted_value_mu=pred,
            unit="MU",
            model_name=meta.get("model_type", "Lasso Pipeline"),
            model_version_or_config=f"alpha={meta.get('alpha', 0.001)}",
            forecast_horizon="1 calendar day ahead",
            data_availability_note=f"Used observed data up to {max_obs_date.isoformat()}; required lags/rolling windows checked (no imputation).",
        )
