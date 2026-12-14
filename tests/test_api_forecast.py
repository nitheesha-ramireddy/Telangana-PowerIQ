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
