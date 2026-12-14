"""API tests for analytics endpoints (mocked service)."""

from __future__ import annotations

from unittest.mock import patch

from fastapi.testclient import TestClient

from poweriq.api.main import app


client = TestClient(app)


def test_daily_ok():
    with patch("poweriq.api.routes.analytics._service.get_daily") as m:
        m.return_value = {
            "observations": [{"date": "2024-01-01", "energy_met": 100.0, "unit": "MU"}],
            "requested_start": "2024-01-01",
            "requested_end": "2024-01-01",
            "first_available_date": "2020-01-01",
            "last_available_date": "2026-12-10",
            "count": 1,
            "missing_dates_in_range": [],
        }
        resp = client.get("/api/v1/analytics/energy/daily")
        assert resp.status_code == 200
        data = resp.json()
        assert "observations" in data
        assert data["count"] == 1


def test_daily_invalid_range():
    with patch("poweriq.api.routes.analytics._service.get_daily") as m:
        m.side_effect = ValueError("start_date must be <= end_date")
        resp = client.get("/api/v1/analytics/energy/daily?start_date=2025-01-01&end_date=2024-01-01")
        assert resp.status_code == 422


def test_monthly_ok():
    with patch("poweriq.api.routes.analytics._service.get_monthly") as m:
        m.return_value = {"months": [], "note": "test"}
        resp = client.get("/api/v1/analytics/energy/monthly")
        assert resp.status_code == 200


def test_yearly_ok():
    with patch("poweriq.api.routes.analytics._service.get_yearly") as m:
        m.return_value = {"years": [], "note": "test"}
        resp = client.get("/api/v1/analytics/energy/yearly")
        assert resp.status_code == 200


def test_availability_ok():
    with patch("poweriq.api.routes.analytics._service.get_availability") as m:
        m.return_value = {
            "metric_name": "energy_met",
            "unit": "MU",
            "first_available_date": "2020-01-01",
            "last_available_date": "2026-12-10",
            "total_observation_count": 2534,
            "distinct_observation_dates": 2534,
            "missing_calendar_dates_in_range": [],
            "data_source_identifier": "tgslcc_psp (state-level, district_id null)",
        }
        resp = client.get("/api/v1/analytics/energy/availability")
        assert resp.status_code == 200
        assert resp.json()["metric_name"] == "energy_met"
