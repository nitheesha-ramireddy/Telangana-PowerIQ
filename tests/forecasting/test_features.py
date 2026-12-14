"""Tests for leakage-safe feature engineering (synthetic data)."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from poweriq.forecasting.features import build_feature_rows


def test_lag_and_rolling_basic_eligibility():
    obs = {}
    base = date(2024, 1, 1)
    for i in range(30):
        d = base + timedelta(days=i)
        obs[d] = float(i + 1)
    rows = build_feature_rows(obs, {"all": (date(2024, 1, 1), date(2024, 1, 30))})
    r = [x for x in rows if x.target_date == date(2024, 1, 30)][0]
    assert r.eligible is True
    assert r.features["lag_1"] == 29.0
    assert r.features["lag_2"] == 28.0
    assert r.forecast_origin_date == date(2024, 1, 29)


def test_lag_missing_calendar_date_makes_ineligible():
    obs = {}
    base = date(2024, 1, 1)
    for i in range(30):
        d = base + timedelta(days=i)
        obs[d] = float(i + 1)
    del obs[date(2024, 1, 28)]
    rows = build_feature_rows(obs, {"all": (date(2024, 1, 1), date(2024, 1, 30))})
    r = [x for x in rows if x.target_date == date(2024, 1, 30)][0]
    assert r.eligible is False
    assert "lag_2" in (r.ineligible_reason or "")


def test_rolling_window_requires_all_dates():
    obs = {}
    base = date(2024, 1, 1)
    for i in range(30):
        d = base + timedelta(days=i)
        obs[d] = float(i + 1)
    rows = build_feature_rows(obs, {"all": (date(2024, 1, 1), date(2024, 1, 30))})
    r = [x for x in rows if x.target_date == date(2024, 1, 30)][0]
    assert r.eligible is True
    assert r.features["rolling_mean_3"] == pytest.approx((27.0 + 28.0 + 29.0) / 3.0)

    obs2 = dict(obs)
    del obs2[date(2024, 1, 28)]
    rows2 = build_feature_rows(obs2, {"all": (date(2024, 1, 1), date(2024, 1, 30))})
    r2 = [x for x in rows2 if x.target_date == date(2024, 1, 30)][0]
    assert r2.eligible is False


def test_no_future_leakage_in_features():
    obs = {}
    base = date(2024, 1, 1)
    for i in range(40):  # enough for lag_28 when target is 2024-02-09
        d = base + timedelta(days=i)
        obs[d] = float(i + 1)
    # target 2024-02-09 is day 39 from start (0-indexed i=39 => 2024-02-09), origin 2024-02-08 (i=38, value 39)
    rows = build_feature_rows(obs, {"all": (date(2024, 1, 1), date(2024, 2, 9))})
    r = [x for x in rows if x.target_date == date(2024, 2, 9)][0]
    assert r.features["lag_1"] == 39.0  # 2024-02-08
    assert r.forecast_origin_date == date(2024, 2, 8)


def test_split_assignment():
    obs = {}
    base = date(2024, 1, 1)
    for i in range(40):
        d = base + timedelta(days=i)
        obs[d] = float(i + 1)
    splits = {"train": (date(2024, 1, 5), date(2024, 1, 31)), "val": (date(2024, 2, 1), date(2024, 2, 10))}
    rows = build_feature_rows(obs, splits)
    r = [x for x in rows if x.target_date == date(2024, 2, 5)][0]
    assert r.split == "val"


def test_target_missing_makes_ineligible():
    obs = {}
    base = date(2024, 1, 1)
    for i in range(40):
        d = base + timedelta(days=i)
        obs[d] = float(i + 1)
    del obs[date(2024, 2, 5)]  # remove target
    rows = build_feature_rows(obs, {"all": (date(2024, 1, 1), date(2024, 2, 9))})
    r5 = [x for x in rows if x.target_date == date(2024, 2, 5)]
    assert len(r5) == 1
    assert r5[0].eligible is False
    assert "missing target" in (r5[0].ineligible_reason or "")
