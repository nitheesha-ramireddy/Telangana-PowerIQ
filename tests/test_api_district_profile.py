"""API tests for district connection-profile endpoint."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from poweriq.api.main import app
from poweriq.api.services.district_profile_service import DistrictProfileService


client = TestClient(app)


def test_connection_profile_ok_real_artifact():
    resp = client.get("/api/v1/analytics/districts/connection-profile?reporting_year=2023-24")
    assert resp.status_code == 200
    data = resp.json()
    assert data["reporting_year"] == "2023-24"
    assert data["metric"]["name"] == "electrical_connections_distribution_pct"
    assert data["metric"]["unit"] == "percent"
    assert data["metric"]["value_semantics"] == "connection_share_not_consumption"
    assert "not electricity consumption" in data["metric"]["definition"].lower()
    assert data["source"]["publication"] == "Telangana Socio Economic Outlook 2024 (Government of Telangana)"
    assert data["source"]["figure"].startswith("Fig 4.1")
    assert data["source"]["source_url"].startswith("https://www.telangana.gov.in/")
    assert data["coverage"]["source_row_count"] == 32
    assert data["coverage"]["merged_row_count"] == 1
    rows = data["rows"]
    assert len(rows) == 32
    # no separate Mulugu
    names = [r["source_district_name"] for r in rows]
    assert "Mulugu" not in names
    assert "mulugu" not in [n.lower() for n in names]
    # Jayashankar merged
    jay = [r for r in rows if r["source_district_name"] == "Jayashankar*"]
    assert len(jay) == 1
    jay = jay[0]
    assert jay["is_merged_source_row"] is True
    assert jay["merged_districts"] == ["Jayashankar", "Mulugu"]
    assert "Including Mulugu" in (jay["merge_note"] or "")
    assert jay["domestic_pct"] == 67.1
    assert jay["agricultural_pct"] == 23.6
    assert jay["industrial_other_pct"] == 9.3
    # expected fields
    for r in rows:
        for k in ("source_district_name", "domestic_pct", "agricultural_pct", "industrial_other_pct", "row_sum_pct", "unit", "is_merged_source_row", "merged_districts", "verification_status"):
            assert k in r
        assert r["unit"] == "percent"
        assert 0 <= r["domestic_pct"] <= 100
        assert 0 <= r["agricultural_pct"] <= 100
        assert 0 <= r["industrial_other_pct"] <= 100
    # no consumption/forecast payload keys
    forbidden = {"energy_met", "total_energy_met", "predicted_energy_consumption_mu", "predicted_monthly_energy_consumption_mu", "forecast_date", "forecast_month"}
    assert forbidden.isdisjoint(set(data.keys()))
    assert forbidden.isdisjoint(set(rows[0].keys()))


def test_connection_profile_default_year():
    resp = client.get("/api/v1/analytics/districts/connection-profile")
    assert resp.status_code == 200
    assert resp.json()["reporting_year"] == "2023-24"


def test_connection_profile_unsupported_year_422():
    resp = client.get("/api/v1/analytics/districts/connection-profile?reporting_year=2021-22")
    assert resp.status_code == 422
    detail = resp.json()["detail"]
    assert "2021-22" in detail
    assert "manual visual review" in detail.lower()


def test_connection_profile_unknown_year_422():
    resp = client.get("/api/v1/analytics/districts/connection-profile?reporting_year=2022-23")
    assert resp.status_code == 422
    assert "Unsupported reporting_year" in resp.json()["detail"]


def test_connection_profile_invalid_artifact_returns_500(tmp_path: Path):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"reporting_year": "2023-24", "rows": []}), encoding="utf-8")
    svc = DistrictProfileService(data_file=bad)
    with patch("poweriq.api.routes.district_profile._service", svc):
        resp = client.get("/api/v1/analytics/districts/connection-profile?reporting_year=2023-24")
    assert resp.status_code == 500
    assert resp.json()["detail"] == "Internal server error"


def test_connection_profile_missing_artifact_returns_500(tmp_path: Path):
    svc = DistrictProfileService(data_file=tmp_path / "missing.json")
    with patch("poweriq.api.routes.district_profile._service", svc):
        resp = client.get("/api/v1/analytics/districts/connection-profile?reporting_year=2023-24")
    assert resp.status_code == 500
    assert resp.json()["detail"] == "Internal server error"
