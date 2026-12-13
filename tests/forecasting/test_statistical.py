"""Tests for statistical forecasting helpers (synthetic, no DB)."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pytest

from poweriq.forecasting.statistical import (
    build_calendar_series,
    find_latest_contiguous_segment_ending_at,
    rolling_origin_sarimax,
    rolling_origin_ets,
)


def test_build_calendar_series_has_nan_for_missing():
    obs = {date(2024, 1, 1): 10.0, date(2024, 1, 3): 12.0}
    s = build_calendar_series(obs, date(2024, 1, 1), date(2024, 1, 3))
    assert s.iloc[0] == 10.0
    assert np.isnan(s.iloc[1])
    assert s.iloc[2] == 12.0


def test_find_contiguous_segment_breaks_on_gap():
    obs = {
        date(2024, 1, 1): 1.0,
        date(2024, 1, 2): 2.0,
        # gap on 2024-01-03
        date(2024, 1, 4): 4.0,
        date(2024, 1, 5): 5.0,
    }
    seg = find_latest_contiguous_segment_ending_at(obs, date(2024, 1, 5))
    assert seg == [date(2024, 1, 4), date(2024, 1, 5)]
    seg2 = find_latest_contiguous_segment_ending_at(obs, date(2024, 1, 2))
    assert seg2 == [date(2024, 1, 1), date(2024, 1, 2)]


def test_ets_unavailable_when_origin_missing():
    obs = {date(2024, 1, 1): 1.0, date(2024, 1, 3): 3.0}  # 01-02 missing
    recs = rolling_origin_ets(
        obs,
        [date(2024, 1, 3)],
        config_name="ETS(A,N,N)",
        trend=None,
        damped_trend=False,
        seasonal=None,
        seasonal_periods=None,
        min_segment_len=2,
    )
    assert len(recs) == 1
    assert recs[0].eligible is False
    assert "not observed" in (recs[0].unavailable_reason or "").lower()


def test_sarimax_forecast_origin_alignment_synthetic():
    # Build a simple series with a gap; ensure it runs without crashing and respects alignment
    obs = {}
    d = date(2024, 1, 1)
    v = 100.0
    for i in range(30):
        cur = d + timedelta(days=i)
        if cur == date(2024, 1, 15):
            continue  # gap
        obs[cur] = v + i * 0.1
    target = [date(2024, 1, 20)]
    recs = rolling_origin_sarimax(obs, target, (1, 1, 1), (0, 0, 0, 0), "ARIMA(1,1,1)", date(2024, 1, 1))
    assert len(recs) == 1
    # Either eligible (if actual exists and fit ok) or has reason; just check structure
    assert recs[0].forecast_date == date(2024, 1, 20)
    assert recs[0].forecast_origin_date == date(2024, 1, 19)
