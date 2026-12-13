"""Unit tests for forecasting metrics (synthetic data)."""

from __future__ import annotations

import math

import pytest

from poweriq.forecasting.metrics import compute_all_metrics, mae, mape, rmse, smape, wape
from poweriq.forecasting.baselines import naive_forecasts
from poweriq.forecasting.evaluate import common_date_intersection


def test_mae_rmse_basic():
    actual = [10.0, 20.0, 30.0]
    pred = [12.0, 18.0, 33.0]
    # errors: -2, +2, -3 => abs 2,2,3 sum7 mae7/3, sq 4,4,9 sum17 rmse sqrt(17/3)
    rmae = mae(actual, pred)
    assert rmae.value == pytest.approx(7.0 / 3.0)
    rrmse = rmse(actual, pred)
    assert rrmse.value == pytest.approx(math.sqrt(17.0 / 3.0))


def test_wape_basic():
    actual = [10.0, 20.0]
    pred = [9.0, 23.0]
    # abs errs 1,3 sum4; sum|actual| 30 => 4/30*100
    rw = wape(actual, pred)
    assert rw.value == pytest.approx((4.0 / 30.0) * 100.0)


def test_wape_zero_denominator():
    actual = [0.0, 0.0]
    pred = [1.0, 2.0]
    rw = wape(actual, pred)
    assert rw.value is None
    assert "undefined" in rw.note.lower() or "zero" in rw.note.lower()


def test_mape_skips_zero_actual():
    actual = [0.0, 10.0, 20.0]
    pred = [5.0, 11.0, 18.0]
    # only 10->10% err, 20->10% err => mean 10
    rm = mape(actual, pred)
    assert rm.value == pytest.approx(10.0)
    assert rm.n == 2
    assert "skipped 1" in rm.note


def test_mape_all_zero_actual():
    actual = [0.0, 0.0]
    pred = [1.0, 1.0]
    rm = mape(actual, pred)
    assert rm.value is None


def test_smape_basic_and_both_zero():
    actual = [10.0, 0.0]
    pred = [12.0, 0.0]
    # first: | -2 | / ((10+12)/2)=2/11*100; second both zero skipped
    rs = smape(actual, pred)
    assert rs.n == 1
    assert rs.value == pytest.approx(100.0 * 2.0 / 11.0)
    assert "skipped 1" in rs.note


def test_compute_all_metrics_empty():
    res = compute_all_metrics([], [])
    assert res["MAE"].value is None
    assert res["MAE"].n == 0


def test_fair_common_date_evaluation_intersection():
    from datetime import date

    # method A eligible on 1,2,3; method B eligible on 2,3,4
    class R:
        def __init__(self, d, eligible, pred, actual):
            self.forecast_date = d
            self.eligible = eligible
            self.predicted_value = pred
            self.actual_value = actual

    recs_a = [
        R(date(2024, 1, 1), True, 1.0, 1.0),
        R(date(2024, 1, 2), True, 2.0, 2.0),
        R(date(2024, 1, 3), True, 3.0, 3.0),
    ]
    recs_b = [
        R(date(2024, 1, 2), True, 2.0, 2.0),
        R(date(2024, 1, 3), True, 3.0, 3.0),
        R(date(2024, 1, 4), True, 4.0, 4.0),
    ]
    common = common_date_intersection({"A": recs_a, "B": recs_b})
    assert common == {date(2024, 1, 2), date(2024, 1, 3)}
