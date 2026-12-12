"""Mocked unit tests for Open-Meteo collector."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import requests

from poweriq.collectors.open_meteo_collector import fetch_open_meteo_archive


def test_open_meteo_provenance_and_cache(tmp_path: Path):
    fake_resp = {
        "latitude": 17.3,
        "longitude": 78.4,
        "hourly": {
            "time": ["2025-12-01T00:00"],
            "temperature_2m": [25.0],
        },
        "hourly_units": {"temperature_2m": "°C"},
    }
    mock_resp = Mock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = fake_resp
    mock_resp.raise_for_status = Mock()

    with patch("poweriq.collectors.open_meteo_collector.requests.get", return_value=mock_resp):
        result = fetch_open_meteo_archive(
            latitude=17.3,
            longitude=78.4,
            start_date="2025-12-01",
            end_date="2025-12-01",
            out_dir=tmp_path,
        )
    assert result["cached"] is False
    assert "_provenance" in result["data"]
    assert result["data"]["_provenance"]["provider"] == "open-meteo"
    assert "model_note" in result["data"]["_provenance"]
    # cache file exists
    assert Path(result["cache_path"]).exists()
    cached = json.loads(Path(result["cache_path"]).read_text(encoding="utf-8"))
    assert cached["_provenance"]["provider"] == "open-meteo"


def test_open_meteo_network_failure_raises(tmp_path: Path):
    with patch("poweriq.collectors.open_meteo_collector.requests.get", side_effect=requests.ConnectionError("boom")):
        with pytest.raises(RuntimeError):
            fetch_open_meteo_archive(
                latitude=17.3,
                longitude=78.4,
                start_date="2025-12-01",
                end_date="2025-12-01",
                out_dir=tmp_path,
                max_retries=2,
            )
