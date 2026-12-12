"""Basic tests for Open-Meteo collector helpers (no network)."""

from poweriq.collectors.open_meteo_collector import fetch_open_meteo_archive, DEFAULT_HOURLY


def test_default_hourly_contains_expected_vars():
    assert "temperature_2m" in DEFAULT_HOURLY
    assert "apparent_temperature" in DEFAULT_HOURLY
    assert "relative_humidity_2m" in DEFAULT_HOURLY
    assert "precipitation" in DEFAULT_HOURLY
    assert "wind_speed_10m" in DEFAULT_HOURLY
