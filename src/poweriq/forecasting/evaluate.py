"""Run baseline forecasting evaluation with chronological splits and gap-aware rules."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, timedelta
from typing import Any

from poweriq.forecasting.baselines import (
    ForecastRecord,
    moving_average_7_trailing_forecasts,
    naive_forecasts,
    seasonal_naive_annual_forecasts,
    seasonal_naive_weekly_forecasts,
)
from poweriq.forecasting.metrics import compute_all_metrics


DEFAULT_SPLITS: dict[str, tuple[date, date]] = {
    "train": (date(2020, 1, 1), date(2023, 12, 31)),
    "validation": (date(2024, 1, 1), date(2025, 12, 31)),
    "test": (date(2026, 1, 1), date(2026, 12, 10)),
}


def daterange_inclusive(start: date, end: date):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def run_baselines_for_window(
    obs: dict[date, float],
    start: date,
    end: date,
) -> dict[str, list[ForecastRecord]]:
    target_dates = list(daterange_inclusive(start, end))
    results = {
        "naive": naive_forecasts(obs, target_dates),
        "seasonal_naive_weekly": seasonal_naive_weekly_forecasts(obs, target_dates),
        "seasonal_naive_annual_365": seasonal_naive_annual_forecasts(obs, target_dates),
        "moving_average_7_trailing": moving_average_7_trailing_forecasts(obs, target_dates),
    }
    return results


def summarize_records(records: list[ForecastRecord]) -> dict[str, Any]:
    eligible = [r for r in records if r.eligible and r.predicted_value is not None and r.actual_value is not None]
    unavailable = [r for r in records if not r.eligible]
    # counts by reason (coarse)
    reasons: dict[str, int] = {}
    for r in unavailable:
        key = r.unavailable_reason or "unknown"
        reasons[key] = reasons.get(key, 0) + 1
    actuals = [r.actual_value for r in eligible]  # type: ignore[list-item]
    preds = [r.predicted_value for r in eligible]  # type: ignore[list-item]
    metrics = compute_all_metrics(actuals, preds)
    return {
        "n_attempted_target_dates": len(records),
        "n_eligible": len(eligible),
        "n_unavailable": len(unavailable),
        "unavailable_reasons_sample": dict(sorted(reasons.items(), key=lambda x: -x[1])[:10]),
        "metrics": {k: {"value": v.value, "n": v.n, "note": v.note} for k, v in metrics.items()},
        "eligible_date_min": min((r.forecast_date for r in eligible)).isoformat() if eligible else None,
        "eligible_date_max": max((r.forecast_date for r in eligible)).isoformat() if eligible else None,
    }


def common_date_intersection(records_by_method: dict[str, list[ForecastRecord]]) -> set[date]:
    sets: list[set[date]] = []
    for method, recs in records_by_method.items():
        elig = {r.forecast_date for r in recs if r.eligible and r.predicted_value is not None and r.actual_value is not None}
        sets.append(elig)
    if not sets:
        return set()
    common = sets[0].copy()
    for s in sets[1:]:
        common &= s
    return common


def evaluate_splits(obs: dict[date, float], splits: dict[str, tuple[date, date]] | None = None) -> dict[str, Any]:
    splits = splits or DEFAULT_SPLITS
    out: dict[str, Any] = {"splits": {}}
    for split_name, (start, end) in splits.items():
        recs_by_method = run_baselines_for_window(obs, start, end)
        split_summary: dict[str, Any] = {
            "window": {"start": start.isoformat(), "end": end.isoformat()},
            "methods": {},
        }
        # per-method
        for method, recs in recs_by_method.items():
            split_summary["methods"][method] = summarize_records(recs)
        # common intersection within split
        common = common_date_intersection(recs_by_method)
        split_summary["common_intersection"] = {
            "n_dates": len(common),
            "min_date": min(common).isoformat() if common else None,
            "max_date": max(common).isoformat() if common else None,
        }
        # metrics on common intersection
        if common:
            common_sorted = sorted(common)
            common_metrics_by_method = {}
            for method, recs in recs_by_method.items():
                rec_map = {r.forecast_date: r for r in recs}
                actuals = [rec_map[d].actual_value for d in common_sorted]  # type: ignore[list-item]
                preds = [rec_map[d].predicted_value for d in common_sorted]  # type: ignore[list-item]
                mres = compute_all_metrics(actuals, preds)
                common_metrics_by_method[method] = {
                    k: {"value": v.value, "n": v.n, "note": v.note} for k, v in mres.items()
                }
            split_summary["common_intersection"]["metrics_by_method"] = common_metrics_by_method
        else:
            split_summary["common_intersection"]["metrics_by_method"] = {}
        out["splits"][split_name] = split_summary
    return out
