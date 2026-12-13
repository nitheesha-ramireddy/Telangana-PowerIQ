"""Baseline forecasting methods for daily energy_met (calendar-date aware, no imputation)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any


@dataclass(frozen=True)
class ForecastRecord:
    method: str
    forecast_date: date
    forecast_origin_date: date | None  # primary origin / latest source date used
    source_dates: tuple[date, ...]
    predicted_value: float | None
    actual_value: float | None
    eligible: bool  # True if we have actual_value and prediction is available
    unavailable_reason: str | None


def _get(obs: dict[date, float], d: date) -> float | None:
    return obs.get(d)


def naive_forecasts(obs: dict[date, float], target_dates: list[date]) -> list[ForecastRecord]:
    """forecast(t) = actual(t-1) only if t-1 exists."""
    records: list[ForecastRecord] = []
    for t in sorted(target_dates):
        src = t - timedelta(days=1)
        actual = _get(obs, t)
        src_val = _get(obs, src)
        if src_val is None:
            records.append(
                ForecastRecord(
                    method="naive",
                    forecast_date=t,
                    forecast_origin_date=None,
                    source_dates=(),
                    predicted_value=None,
                    actual_value=actual,
                    eligible=False,
                    unavailable_reason=f"missing source date {src.isoformat()} (t-1)",
                )
            )
        else:
            pred = float(src_val)
            eligible = actual is not None
            records.append(
                ForecastRecord(
                    method="naive",
                    forecast_date=t,
                    forecast_origin_date=src,
                    source_dates=(src,),
                    predicted_value=pred,
                    actual_value=actual,
                    eligible=eligible,
                    unavailable_reason=None if eligible else "missing actual for forecast_date",
                )
            )
    return records


def seasonal_naive_weekly_forecasts(obs: dict[date, float], target_dates: list[date]) -> list[ForecastRecord]:
    """forecast(t) = actual(t-7) only if t-7 exists."""
    records: list[ForecastRecord] = []
    for t in sorted(target_dates):
        src = t - timedelta(days=7)
        actual = _get(obs, t)
        src_val = _get(obs, src)
        if src_val is None:
            records.append(
                ForecastRecord(
                    method="seasonal_naive_weekly",
                    forecast_date=t,
                    forecast_origin_date=None,
                    source_dates=(),
                    predicted_value=None,
                    actual_value=actual,
                    eligible=False,
                    unavailable_reason=f"missing source date {src.isoformat()} (t-7)",
                )
            )
        else:
            pred = float(src_val)
            eligible = actual is not None
            records.append(
                ForecastRecord(
                    method="seasonal_naive_weekly",
                    forecast_date=t,
                    forecast_origin_date=src,
                    source_dates=(src,),
                    predicted_value=pred,
                    actual_value=actual,
                    eligible=eligible,
                    unavailable_reason=None if eligible else "missing actual for forecast_date",
                )
            )
    return records


def seasonal_naive_annual_forecasts(obs: dict[date, float], target_dates: list[date]) -> list[ForecastRecord]:
    """forecast(t) = actual(t-365) only if t-365 exists (fixed 365-day lag).

    Leap-year limitation: this does not align to calendar anniversaries in leap years
    (e.g. Mar 1 after Feb 29 context) except by fixed offset; documented for transparency.
    """
    records: list[ForecastRecord] = []
    for t in sorted(target_dates):
        src = t - timedelta(days=365)
        actual = _get(obs, t)
        src_val = _get(obs, src)
        if src_val is None:
            records.append(
                ForecastRecord(
                    method="seasonal_naive_annual_365",
                    forecast_date=t,
                    forecast_origin_date=None,
                    source_dates=(),
                    predicted_value=None,
                    actual_value=actual,
                    eligible=False,
                    unavailable_reason=f"missing source date {src.isoformat()} (t-365)",
                )
            )
        else:
            pred = float(src_val)
            eligible = actual is not None
            records.append(
                ForecastRecord(
                    method="seasonal_naive_annual_365",
                    forecast_date=t,
                    forecast_origin_date=src,
                    source_dates=(src,),
                    predicted_value=pred,
                    actual_value=actual,
                    eligible=eligible,
                    unavailable_reason=None if eligible else "missing actual for forecast_date",
                )
            )
    return records


def moving_average_7_trailing_forecasts(obs: dict[date, float], target_dates: list[date]) -> list[ForecastRecord]:
    """forecast(t) = mean(actual(t-1)..actual(t-7)) only if ALL 7 calendar dates exist."""
    records: list[ForecastRecord] = []
    for t in sorted(target_dates):
        src_dates = tuple(t - timedelta(days=i) for i in range(1, 8))  # t-1 .. t-7
        actual = _get(obs, t)
        vals: list[float] = []
        missing: list[date] = []
        for sd in src_dates:
            v = _get(obs, sd)
            if v is None:
                missing.append(sd)
            else:
                vals.append(float(v))
        if missing:
            records.append(
                ForecastRecord(
                    method="moving_average_7_trailing",
                    forecast_date=t,
                    forecast_origin_date=None,
                    source_dates=(),
                    predicted_value=None,
                    actual_value=actual,
                    eligible=False,
                    unavailable_reason=f"missing {len(missing)} of 7 trailing calendar dates; first missing={missing[0].isoformat()}",
                )
            )
        else:
            pred = sum(vals) / len(vals)
            eligible = actual is not None
            records.append(
                ForecastRecord(
                    method="moving_average_7_trailing",
                    forecast_date=t,
                    forecast_origin_date=src_dates[0],  # t-1 is the latest source
                    source_dates=src_dates,
                    predicted_value=pred,
                    actual_value=actual,
                    eligible=eligible,
                    unavailable_reason=None if eligible else "missing actual for forecast_date",
                )
            )
    return records
