"""Unit tests for baseline forecasting (synthetic data, no DB)."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from poweriq.forecasting.baselines import (
    moving_average_7_trailing_forecasts,
    naive_forecasts,
    seasonal_naive_annual_forecasts,
    seasonal_naive_weekly_forecasts,
)
from poweriq.forecasting.data import EnergyMetPoint, validate_energy_met_series
from poweriq.forecasting.evaluate import DEFAULT_SPLITS, evaluate_splits


def test_naive_consecutive_dates():
    obs = {
        date(2024, 1, 1): 100.0,
        date(2024, 1, 2): 110.0,
        date(2024, 1, 3): 105.0,
    }
    recs = naive_forecasts(obs, [date(2024, 1, 2), date(2024, 1, 3)])
    assert recs[0].forecast_date == date(2024, 1, 2)
    assert recs[0].eligible is True
    assert recs[0].predicted_value == 100.0
    assert recs[0].actual_value == 110.0
    assert recs[0].source_dates == (date(2024, 1, 1),)

    assert recs[1].predicted_value == 110.0
    assert recs[1].actual_value == 105.0
    assert recs[1].eligible is True


def test_naive_unavailable_after_missing_calendar_date():
    # t-1 missing => naive unavailable
    obs = {
        date(2024, 1, 1): 100.0,
        # 2024-01-02 missing
        date(2024, 1, 3): 105.0,
    }
    recs = naive_forecasts(obs, [date(2024, 1, 3)])
    assert len(recs) == 1
    assert recs[0].eligible is False
    assert recs[0].predicted_value is None
    assert "missing source date 2024-01-02" in (recs[0].unavailable_reason or "")


def test_weekly_seasonal_lag_availability():
    obs = {
        date(2024, 1, 1): 50.0,
        date(2024, 1, 8): 60.0,
    }
    recs = seasonal_naive_weekly_forecasts(obs, [date(2024, 1, 8)])
    assert recs[0].eligible is True
    assert recs[0].predicted_value == 50.0
    assert recs[0].source_dates == (date(2024, 1, 1),)

    # missing t-7
    obs2 = {date(2024, 1, 8): 60.0}
    recs2 = seasonal_naive_weekly_forecasts(obs2, [date(2024, 1, 8)])
    assert recs2[0].eligible is False


def test_annual_seasonal_lag_availability_and_leap_year_note():
    # Fixed 365-day lag: availability depends on exact calendar date presence.
    obs = {
        date(2023, 3, 2): 70.0,  # 2024-03-01 - 365 days == 2023-03-02 (leap year effect)
        date(2024, 3, 1): 90.0,
    }
    recs = seasonal_naive_annual_forecasts(obs, [date(2024, 3, 1)])
    assert recs[0].eligible is True
    assert recs[0].predicted_value == 70.0
    assert recs[0].source_dates == (date(2023, 3, 2),)

    # If the exact 365-day-before date is missing, forecast is unavailable.
    obs2 = {
        date(2023, 3, 1): 70.0,  # wrong date for this offset
        date(2024, 3, 1): 90.0,
    }
    recs2 = seasonal_naive_annual_forecasts(obs2, [date(2024, 3, 1)])
    assert recs2[0].eligible is False


def test_moving_average_complete_and_incomplete_windows():
    # complete window: t-1..t-7 all present
    base = date(2024, 1, 10)
    obs = {}
    vals = []
    for i in range(1, 8):  # t-1 .. t-7
        d = base - timedelta(days=i)
        v = float(100 + i)
        obs[d] = v
        vals.append(v)
    obs[base] = 999.0
    recs = moving_average_7_trailing_forecasts(obs, [base])
    assert recs[0].eligible is True
    assert recs[0].predicted_value == pytest.approx(sum(vals) / 7.0)
    assert len(recs[0].source_dates) == 7

    # incomplete: remove one day
    obs2 = dict(obs)
    missing_day = base - timedelta(days=3)
    del obs2[missing_day]
    recs2 = moving_average_7_trailing_forecasts(obs2, [base])
    assert recs2[0].eligible is False
    assert "missing" in (recs2[0].unavailable_reason or "").lower()


def test_forecast_origin_leakage_prevention():
    # naive must not use t or after; it uses t-1 only
    obs = {date(2024, 1, 1): 1.0, date(2024, 1, 2): 2.0, date(2024, 1, 3): 3.0}
    recs = naive_forecasts(obs, [date(2024, 1, 3)])
    assert recs[0].source_dates == (date(2024, 1, 2),)  # uses t-1, not t
    assert recs[0].forecast_origin_date == date(2024, 1, 2)


def test_chronological_split_boundaries():
    # ensure evaluate_splits uses the defined windows
    assert DEFAULT_SPLITS["train"] == (date(2020, 1, 1), date(2023, 12, 31))
    assert DEFAULT_SPLITS["validation"] == (date(2024, 1, 1), date(2025, 12, 31))
    assert DEFAULT_SPLITS["test"] == (date(2026, 1, 1), date(2026, 12, 10))


def test_duplicate_date_detection_in_validation():
    pts = [
        EnergyMetPoint(observation_date=date(2024, 1, 1), value=1.0, unit="MU"),
        EnergyMetPoint(observation_date=date(2024, 1, 1), value=2.0, unit="MU"),
    ]
    with pytest.raises(ValueError, match="Duplicate"):
        validate_energy_met_series(pts)


def test_series_must_be_ascending_unique():
    pts = [
        EnergyMetPoint(observation_date=date(2024, 1, 2), value=1.0, unit="MU"),
        EnergyMetPoint(observation_date=date(2024, 1, 1), value=2.0, unit="MU"),
    ]
    with pytest.raises(ValueError):
        validate_energy_met_series(pts)
