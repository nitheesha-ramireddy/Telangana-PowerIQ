"""Forecast service: loads Phase 8 Lasso pipeline and generates next-day forecasts."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import joblib
import numpy as np

from poweriq.forecasting.data import load_energy_met_state_series
from poweriq.forecasting.features import build_features_for_prediction
from poweriq.storage.db import SessionLocal, get_engine

TZ_ASIA_KOLKATA = ZoneInfo("Asia/Kolkata")


@dataclass
class ForecastResult:
    latest_actual_observation_date: date
    forecast_origin_date: date
    forecast_date: date
    forecast_generated_at_ist: str
    forecast_horizon: str
    predicted_value_mu: float
    unit: str
    model_name: str
    model_version_or_config: str
    data_availability_note: str
    data_freshness_status: str
    data_freshness_detail: str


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

    @staticmethod
    def _compute_freshness(latest_obs_date: date) -> tuple[str, str]:
        """Explicit rule (Asia/Kolkata): fresh if latest_obs >= today_ist-1 day; delayed if older."""
        today_ist = datetime.now(TZ_ASIA_KOLKATA).date()
        delta_days = (today_ist - latest_obs_date).days
        if delta_days <= 1:
            return (
                "fresh",
                f"Latest actual observation is {latest_obs_date.isoformat()} (IST today {today_ist.isoformat()}); within expected recency.",
            )
        if delta_days == 2:
            return (
                "delayed",
                f"Latest actual observation is {latest_obs_date.isoformat()} (IST today {today_ist.isoformat()}), about {delta_days} day(s) behind expected recent availability.",
            )
        return (
            "delayed",
            f"Latest actual observation is {latest_obs_date.isoformat()} (IST today {today_ist.isoformat()}), {delta_days} day(s) old; source data may be delayed.",
        )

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
        expected_cols = meta.get("feature_columns_in_order", [])
        missing = [c for c in expected_cols if c not in features]
        if missing:
            raise ValueError(f"Missing features vs model metadata: {missing}")
        X = np.array([[float(features[c]) for c in expected_cols]], dtype=float)
        pred = float(pipe.predict(X)[0])
        if not np.isfinite(pred):
            raise ValueError("Model produced non-finite prediction")
        generated_at = datetime.now(TZ_ASIA_KOLKATA).isoformat()
        freshness_status, freshness_detail = self._compute_freshness(max_obs_date)
        return ForecastResult(
            latest_actual_observation_date=max_obs_date,
            forecast_origin_date=built["forecast_origin_date"],
            forecast_date=target_date,
            forecast_generated_at_ist=generated_at,
            forecast_horizon="1 calendar day ahead (target = latest actual observation date + 1 day)",
            predicted_value_mu=pred,
            unit="MU",
            model_name=meta.get("model_type", "Lasso Pipeline"),
            model_version_or_config=f"alpha={meta.get('alpha', 0.001)}",
            data_availability_note=f"Used observed data up to {max_obs_date.isoformat()}; required lags/rolling windows checked (no imputation). Forecast target depends on the latest available actual observation.",
            data_freshness_status=freshness_status,
            data_freshness_detail=freshness_detail,
        )
