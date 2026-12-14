"""Evaluate monthly forecasting baselines (chronological)."""

from __future__ import annotations

from typing import Any

from poweriq.forecasting.metrics import mae, rmse, wape
from poweriq.forecasting.monthly_models import (
    forecast_moving_average_3,
    forecast_naive_last_month,
    forecast_seasonal_naive_12,
)


def evaluate_monthly_baselines(
    history_complete: dict[tuple[int, int], float],
    test_targets: list[tuple[int, int]],
) -> dict[str, Any]:
    """Evaluate three baselines on test_targets. history_complete contains all months known at/before training context as appropriate."""
    methods = {
        "naive_last_month": forecast_naive_last_month,
        "seasonal_naive_12": forecast_seasonal_naive_12,
        "moving_average_3": forecast_moving_average_3,
    }
    results: dict[str, Any] = {}
    for mname, mfn in methods.items():
        actuals = []
        preds = []
        skipped = []
        for (ty, tm) in test_targets:
            if (ty, tm) not in history_complete:
                skipped.append(f"{ty:04d}-{tm:02d}(no_actual)")
                continue
            try:
                fr = mfn(history_complete, ty, tm)
                actuals.append(history_complete[(ty, tm)])
                preds.append(fr.predicted_total_mu)
            except ValueError as e:
                skipped.append(f"{ty:04d}-{tm:02d}({e})")
        if len(actuals) == 0:
            results[mname] = {"n": 0, "skipped": skipped, "MAE": None, "RMSE": None, "WAPE": None}
            continue
        results[mname] = {
            "n": len(actuals),
            "skipped_count": len(skipped),
            "MAE": mae(actuals, preds).value,
            "RMSE": rmse(actuals, preds).value,
            "WAPE": wape(actuals, preds).value,
            "actuals_sum_note": "evaluated on complete months only",
        }
    return results
