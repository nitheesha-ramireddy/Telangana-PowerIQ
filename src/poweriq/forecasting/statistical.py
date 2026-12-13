"""Statistical forecasting (ARIMA/SARIMA via SARIMAX, ETS with constrained segments)."""

from __future__ import annotations

import warnings
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX


@dataclass(frozen=True)
class StatForecastRecord:
    method: str
    config: str
    forecast_date: date
    forecast_origin_date: date | None
    predicted_value: float | None
    actual_value: float | None
    eligible: bool
    unavailable_reason: str | None
    fit_ok: bool
    fit_warning: str | None


@dataclass(frozen=True)
class ETSForecastRecord:
    method: str
    config: str
    forecast_date: date
    forecast_origin_date: date | None
    segment_start: date | None
    segment_length: int
    predicted_value: float | None
    actual_value: float | None
    eligible: bool
    unavailable_reason: str | None
    fit_ok: bool
    fit_warning: str | None


def build_calendar_series(obs: dict[date, float], start: date, end: date) -> pd.Series:
    """Build a daily calendar Series with NaN for missing dates (no imputation of values)."""
    idx = pd.date_range(start=start, end=end, freq="D")
    values = []
    for ts in idx:
        d = ts.date()
        values.append(obs.get(d, np.nan))
    return pd.Series(values, index=idx, dtype=float)


def _sarimax_forecast_one_step(
    y_hist: pd.Series,
    order: tuple[int, int, int],
    seasonal_order: tuple[int, int, int, int] = (0, 0, 0, 0),
) -> tuple[float | None, bool, str | None]:
    """Fit SARIMAX on y_hist (may contain NaN) and forecast 1 step ahead."""
    try:
        with warnings.catch_warnings(record=True) as wlist:
            warnings.simplefilter("always")
            mod = SARIMAX(
                y_hist,
                order=order,
                seasonal_order=seasonal_order,
                enforce_stationarity=False,
                enforce_invertibility=False,
            )
            res = mod.fit(disp=False, maxiter=50)
            fc = res.get_forecast(steps=1)
            pred = float(fc.predicted_mean.iloc[0])
        warn_msg = None
        if wlist:
            warn_msg = "; ".join(str(x.message)[:200] for x in wlist[:3])
        if not np.isfinite(pred):
            return None, True, (warn_msg or "") + " | non-finite forecast"
        return pred, True, warn_msg
    except Exception as e:
        return None, False, f"{type(e).__name__}: {str(e)[:200]}"


def rolling_origin_sarimax(
    obs: dict[date, float],
    target_dates: list[date],
    order: tuple[int, int, int],
    seasonal_order: tuple[int, int, int, int],
    config_name: str,
    series_start: date,
) -> list[StatForecastRecord]:
    """Rolling-origin 1-step forecasts using SARIMAX fitted on history up to origin (t-1).

    Missing dates in history are represented as NaN in the calendar series (not imputed).
    """
    records: list[StatForecastRecord] = []
    if not target_dates:
        return records
    max_t = max(target_dates)
    full_series = build_calendar_series(obs, series_start, max_t)

    for t in sorted(target_dates):
        origin = t - timedelta(days=1)
        actual = obs.get(t)
        if origin < series_start:
            records.append(
                StatForecastRecord(
                    method="sarimax",
                    config=config_name,
                    forecast_date=t,
                    forecast_origin_date=None,
                    predicted_value=None,
                    actual_value=actual,
                    eligible=False,
                    unavailable_reason="origin before series start",
                    fit_ok=False,
                    fit_warning=None,
                )
            )
            continue
        y_hist = full_series.loc[:pd.Timestamp(origin)]
        if y_hist.dropna().shape[0] < 10:
            records.append(
                StatForecastRecord(
                    method="sarimax",
                    config=config_name,
                    forecast_date=t,
                    forecast_origin_date=origin,
                    predicted_value=None,
                    actual_value=actual,
                    eligible=False,
                    unavailable_reason="insufficient history (<10 non-NaN points)",
                    fit_ok=False,
                    fit_warning=None,
                )
            )
            continue
        pred, fit_ok, warn_msg = _sarimax_forecast_one_step(y_hist, order, seasonal_order)
        if not fit_ok or pred is None:
            records.append(
                StatForecastRecord(
                    method="sarimax",
                    config=config_name,
                    forecast_date=t,
                    forecast_origin_date=origin,
                    predicted_value=None,
                    actual_value=actual,
                    eligible=False,
                    unavailable_reason=f"fit/forecast failed: {warn_msg}",
                    fit_ok=False,
                    fit_warning=warn_msg,
                )
            )
            continue
        eligible = actual is not None and np.isfinite(actual)
        records.append(
            StatForecastRecord(
                method="sarimax",
                config=config_name,
                forecast_date=t,
                forecast_origin_date=origin,
                predicted_value=pred,
                actual_value=float(actual) if actual is not None else None,
                eligible=eligible,
                unavailable_reason=None if eligible else "missing actual for forecast_date",
                fit_ok=True,
                fit_warning=warn_msg,
            )
        )
    return records


def find_latest_contiguous_segment_ending_at(obs: dict[date, float], origin: date) -> list[date]:
    """Return list of dates in the contiguous calendar run ending at origin (going backwards)."""
    seg: list[date] = []
    d = origin
    while d in obs:
        seg.append(d)
        d = d - timedelta(days=1)
    seg.reverse()
    return seg


def rolling_origin_ets(
    obs: dict[date, float],
    target_dates: list[date],
    config_name: str,
    trend: str | None,
    damped_trend: bool,
    seasonal: str | None,
    seasonal_periods: int | None,
    min_segment_len: int,
) -> list[ETSForecastRecord]:
    records: list[ETSForecastRecord] = []
    for t in sorted(target_dates):
        origin = t - timedelta(days=1)
        actual = obs.get(t)
        if origin not in obs:
            records.append(
                ETSForecastRecord(
                    method="ets",
                    config=config_name,
                    forecast_date=t,
                    forecast_origin_date=None,
                    segment_start=None,
                    segment_length=0,
                    predicted_value=None,
                    actual_value=actual,
                    eligible=False,
                    unavailable_reason=f"origin {origin.isoformat()} not observed (gap)",
                    fit_ok=False,
                    fit_warning=None,
                )
            )
            continue
        seg = find_latest_contiguous_segment_ending_at(obs, origin)
        if len(seg) < min_segment_len:
            records.append(
                ETSForecastRecord(
                    method="ets",
                    config=config_name,
                    forecast_date=t,
                    forecast_origin_date=origin,
                    segment_start=seg[0] if seg else None,
                    segment_length=len(seg),
                    predicted_value=None,
                    actual_value=actual,
                    eligible=False,
                    unavailable_reason=f"segment too short: {len(seg)} < {min_segment_len}",
                    fit_ok=False,
                    fit_warning=None,
                )
            )
            continue
        y_seg = [obs[d] for d in seg]
        try:
            with warnings.catch_warnings(record=True) as wlist:
                warnings.simplefilter("always")
                mod = ExponentialSmoothing(
                    y_seg,
                    trend=trend,
                    damped_trend=damped_trend if trend is not None else False,
                    seasonal=seasonal,
                    seasonal_periods=seasonal_periods,
                    initialization_method="estimated",
                )
                res = mod.fit(optimized=True)
                fc = res.forecast(steps=1)
                pred = float(fc[0]) if hasattr(fc, "__getitem__") else float(fc.iloc[0])
            warn_msg = None
            if wlist:
                warn_msg = "; ".join(str(x.message)[:200] for x in wlist[:3])
            if not np.isfinite(pred):
                records.append(
                    ETSForecastRecord(
                        method="ets",
                        config=config_name,
                        forecast_date=t,
                        forecast_origin_date=origin,
                        segment_start=seg[0],
                        segment_length=len(seg),
                        predicted_value=None,
                        actual_value=actual,
                        eligible=False,
                        unavailable_reason=f"non-finite forecast: {warn_msg}",
                        fit_ok=True,
                        fit_warning=warn_msg,
                    )
                )
                continue
            eligible = actual is not None and np.isfinite(actual)
            records.append(
                ETSForecastRecord(
                    method="ets",
                    config=config_name,
                    forecast_date=t,
                    forecast_origin_date=origin,
                    segment_start=seg[0],
                    segment_length=len(seg),
                    predicted_value=pred,
                    actual_value=float(actual) if actual is not None else None,
                    eligible=eligible,
                    unavailable_reason=None if eligible else "missing actual for forecast_date",
                    fit_ok=True,
                    fit_warning=warn_msg,
                )
            )
        except Exception as e:
            records.append(
                ETSForecastRecord(
                    method="ets",
                    config=config_name,
                    forecast_date=t,
                    forecast_origin_date=origin,
                    segment_start=seg[0] if seg else None,
                    segment_length=len(seg),
                    predicted_value=None,
                    actual_value=actual,
                    eligible=False,
                    unavailable_reason=f"fit/forecast failed: {type(e).__name__}: {str(e)[:200]}",
                    fit_ok=False,
                    fit_warning=str(e)[:200],
                )
            )
    return records
