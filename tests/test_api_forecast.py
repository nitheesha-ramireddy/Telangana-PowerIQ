"""API tests for forecast endpoints (mocked DB/model where appropriate)."""

from __future__ import annotations

from datetime import date, timedelta
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from poweriq.api.main import app
from poweriq.forecasting.data import EnergyMetPoint


client = TestClient(app)


def test_health_ok():
    resp = client.get("/api/v1/forecast/health")
    assert resp.status_code == 200
    data = resp.json()
    assert "status" in data
    assert data["target_metric"] == "energy_met"
    assert data["target_unit"] == "MU"


def test_model_info_missing_artifact():
    # If model files don't exist in a weird case, but they exist now; test mocked missing
    with patch("poweriq.api.services.forecast_service.ForecastService.model_info") as m:
        m.side_effect = FileNotFoundError("missing")
        resp = client.get("/api/v1/forecast/model")
        assert resp.status_code == 503


def test_latest_forecast_missing_artifact():
    with patch("poweriq.api.services.forecast_service.ForecastService.forecast_latest") as m:
        m.side_effect = FileNotFoundError("missing")
        resp = client.get("/api/v1/forecast/latest")
        assert resp.status_code == 503


def test_latest_forecast_value_error():
    with patch("poweriq.api.services.forecast_service.ForecastService.forecast_latest") as m:
        m.side_effect = ValueError("cannot build features")
        resp = client.get("/api/v1/forecast/latest")
        assert resp.status_code == 422


def test_refresh_endpoint_returns_result():
    fake = {
        "status": "success",
        "message": "Refresh completed.",
        "requested_from": "2026-12-14",
        "requested_to": "2026-12-15",
        "latest_energy_met_before": "2026-12-13",
        "latest_energy_met_after": "2026-12-14",
        "rows_parsed": 1,
        "accepted_inserts_attempted": 15,
        "missing_dates_in_source": ["2026-12-15"],
        "validation_issues": [],
        "dry_run": False,
    }
    with patch("poweriq.api.routes.forecast.run_tgsldc_refresh", return_value=fake) as m:
        resp = client.post("/api/v1/forecast/refresh")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["latest_energy_met_after"] == "2026-12-14"
        assert data["missing_dates_in_source"] == ["2026-12-15"]
        m.assert_called_once_with(from_date=None, to_date=None, dry_run=False)


def test_refresh_endpoint_dry_run_param():
    fake = {
        "status": "dry_run",
        "message": "Dry run completed (no DB writes).",
        "requested_from": "2026-12-14",
        "requested_to": "2026-12-15",
        "latest_energy_met_before": "2026-12-13",
        "latest_energy_met_after": "2026-12-13",
        "rows_parsed": 1,
        "accepted_inserts_attempted": 0,
        "missing_dates_in_source": ["2026-12-15"],
        "validation_issues": [],
        "dry_run": True,
    }
    with patch("poweriq.api.routes.forecast.run_tgsldc_refresh", return_value=fake) as m:
        resp = client.post("/api/v1/forecast/refresh?dry_run=true")
        assert resp.status_code == 200
        assert resp.json()["dry_run"] is True
        m.assert_called_once_with(from_date=None, to_date=None, dry_run=True)


def test_refresh_endpoint_handles_failure():
    with patch("poweriq.api.routes.forecast.run_tgsldc_refresh", side_effect=RuntimeError("boom")):
        resp = client.post("/api/v1/forecast/refresh")
        assert resp.status_code == 500
        assert "Refresh failed" in resp.json()["detail"]
