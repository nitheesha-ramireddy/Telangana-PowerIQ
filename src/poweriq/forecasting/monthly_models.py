"""Simple monthly forecasting baselines for energy_met monthly totals (MU)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class MonthlyForecastResult:
    forecast_year: int
    forecast_month: int
    predicted_total_mu: float
    method: str
    notes: str


def _month_key(y: int, m: int) -> tuple[int, int]:
    return (y, m)


def _prev_month(y: int, m: int) -> tuple[int, int]:
    if m == 1:
        return (y - 1, 12)
    return (y, m - 1)


def _add_months(y: int, m: int, delta: int) -> tuple[int, int]:
    # delta can be negative
    total = y * 12 + (m - 1) + delta
    ny = total // 12
    nm = (total % 12) + 1
    return (ny, nm)


def forecast_naive_last_month(history: dict[tuple[int, int], float], target_y: int, target_m: int) -> MonthlyForecastResult:
    """Predict = total of previous calendar month (if available)."""
    py, pm = _prev_month(target_y, target_m)
    if (py, pm) not in history:
        raise ValueError(f"Naive last-month: missing history for {(py, pm)}")
    return MonthlyForecastResult(
        forecast_year=target_y,
        forecast_month=target_m,
        predicted_total_mu=float(history[(py, pm)]),
        method="naive_last_month",
        notes=f"Predicted as total of {py:04d}-{pm:02d}",
    )


def forecast_seasonal_naive_12(history: dict[tuple[int, int], float], target_y: int, target_m: int) -> MonthlyForecastResult:
    """Predict = total of same calendar month 12 months prior (if available)."""
    sy, sm = _add_months(target_y, target_m, -12)
    if (sy, sm) not in history:
        raise ValueError(f"Seasonal naive 12: missing history for {(sy, sm)}")
    return MonthlyForecastResult(
        forecast_year=target_y,
        forecast_month=target_m,
        predicted_total_mu=float(history[(sy, sm)]),
        method="seasonal_naive_12",
        notes=f"Predicted as total of {sy:04d}-{sm:02d} (12 months prior)",
    )


def forecast_moving_average_3(history: dict[tuple[int, int], float], target_y: int, target_m: int) -> MonthlyForecastResult:
    """Predict = mean of previous 3 complete months (if all available)."""
    vals = []
    for i in range(1, 4):
        yy, mm = _add_months(target_y, target_m, -i)
        if (yy, mm) not in history:
            raise ValueError(f"Moving avg-3: missing history for {(yy, mm)}")
        vals.append(float(history[(yy, mm)]))
    pred = sum(vals) / 3.0
    return MonthlyForecastResult(
        forecast_year=target_y,
        forecast_month=target_m,
        predicted_total_mu=pred,
        method="moving_average_3",
        notes="Mean of previous 3 calendar months",
    )
