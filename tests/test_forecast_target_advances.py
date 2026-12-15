from __future__ import annotations

from datetime import date
from unittest.mock import MagicMock, patch

from poweriq.api.services.forecast_service import ForecastService
from poweriq.forecasting.data import EnergyMetPoint


def _points(end: date, n: int = 400):
    # minimal synthetic series; values don't matter because we mock feature build/model
    start = end.toordinal() - (n - 1)
    return [EnergyMetPoint(observation_date=date.fromordinal(start + i), value=200.0 + i * 0.01, unit="MU") for i in range(n)]


def test_forecast_target_advances_when_latest_actual_advances(tmp_path):
    svc = ForecastService(repo_root=tmp_path)  # artifact paths won't be used because we mock
    fake_meta = {"model_type": "Lasso", "alpha": 0.001, "feature_columns_in_order": ["f1", "f2"]}
    fake_pipe = MagicMock()
    fake_pipe.predict.return_value = [255.5]

    def fake_build(obs, target_date):
        # forecast_origin_date is day before target
        origin = max(obs.keys())
        return {"forecast_origin_date": origin, "features": {"f1": 1.0, "f2": 2.0}, "target_date": target_date}

    with patch.object(ForecastService, "_load_model", return_value=(fake_pipe, fake_meta)), \
         patch("poweriq.api.services.forecast_service.load_energy_met_state_series", return_value=_points(date(2026, 12, 13))), \
         patch("poweriq.api.services.forecast_service.build_features_for_prediction", side_effect=fake_build):
        r1 = svc.forecast_latest()

    with patch.object(ForecastService, "_load_model", return_value=(fake_pipe, fake_meta)), \
         patch("poweriq.api.services.forecast_service.load_energy_met_state_series", return_value=_points(date(2026, 12, 14))), \
         patch("poweriq.api.services.forecast_service.build_features_for_prediction", side_effect=fake_build):
        r2 = svc.forecast_latest()

    assert r1.latest_actual_observation_date.isoformat() == "2026-12-13"
    assert r1.forecast_date.isoformat() == "2026-12-14"
    assert r2.latest_actual_observation_date.isoformat() == "2026-12-14"
    assert r2.forecast_date.isoformat() == "2026-12-15"
    assert r2.predicted_value_mu == 255.5
