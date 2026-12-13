"""Forecast evaluation metrics with explicit zero/edge-case handling."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class MetricResult:
    name: str
    value: float | None
    n: int
    note: str


def compute_errors(actual: Sequence[float], predicted: Sequence[float]) -> list[float]:
    if len(actual) != len(predicted):
        raise ValueError("actual and predicted length mismatch")
    return [float(a) - float(p) for a, p in zip(actual, predicted)]


def mae(actual: Sequence[float], predicted: Sequence[float]) -> MetricResult:
    if len(actual) == 0:
        return MetricResult("MAE", None, 0, "no evaluated points")
    errs = compute_errors(actual, predicted)
    v = sum(abs(e) for e in errs) / len(errs)
    return MetricResult("MAE", v, len(errs), "mean absolute error (same units as target)")


def rmse(actual: Sequence[float], predicted: Sequence[float]) -> MetricResult:
    if len(actual) == 0:
        return MetricResult("RMSE", None, 0, "no evaluated points")
    errs = compute_errors(actual, predicted)
    v = math.sqrt(sum(e * e for e in errs) / len(errs))
    return MetricResult("RMSE", v, len(errs), "root mean squared error (same units as target)")


def wape(actual: Sequence[float], predicted: Sequence[float]) -> MetricResult:
    if len(actual) == 0:
        return MetricResult("WAPE", None, 0, "no evaluated points")
    errs = compute_errors(actual, predicted)
    denom = sum(abs(float(a)) for a in actual)
    if denom == 0.0:
        return MetricResult(
            "WAPE",
            None,
            len(actual),
            "undefined: sum(|actual|)=0 (division by zero); not reported as a number",
        )
    v = (sum(abs(e) for e in errs) / denom) * 100.0
    return MetricResult("WAPE", v, len(actual), "100% * sum|e| / sum|actual|")


def mape(actual: Sequence[float], predicted: Sequence[float]) -> MetricResult:
    if len(actual) == 0:
        return MetricResult("MAPE", None, 0, "no evaluated points")
    # Exclude points where actual == 0 (undefined)
    pct_terms: list[float] = []
    skipped_zero = 0
    for a, p in zip(actual, predicted):
        af = float(a)
        if af == 0.0:
            skipped_zero += 1
            continue
        pct_terms.append(abs((af - float(p)) / af) * 100.0)
    if not pct_terms:
        return MetricResult(
            "MAPE",
            None,
            len(actual),
            f"undefined for all points: all actual==0 or no valid points (skipped_zero_actual={skipped_zero})",
        )
    v = sum(pct_terms) / len(pct_terms)
    note = (
        f"mean of absolute % errors where actual!=0; skipped {skipped_zero} point(s) with actual==0 "
        f"(out of {len(actual)} evaluated pairs)"
    )
    return MetricResult("MAPE", v, len(pct_terms), note)


def smape(actual: Sequence[float], predicted: Sequence[float]) -> MetricResult:
    """Symmetric MAPE (common form): 100% * mean(2|a-p|/(|a|+|p|)) with care when both zero."""
    if len(actual) == 0:
        return MetricResult("sMAPE", None, 0, "no evaluated points")
    terms: list[float] = []
    skipped_both_zero = 0
    for a, p in zip(actual, predicted):
        af = float(a)
        pf = float(p)
        denom = (abs(af) + abs(pf)) / 2.0
        if denom == 0.0:
            skipped_both_zero += 1
            continue
        terms.append(100.0 * abs(af - pf) / denom)
    if not terms:
        return MetricResult(
            "sMAPE",
            None,
            len(actual),
            f"undefined for all points (skipped_both_zero={skipped_both_zero})",
        )
    v = sum(terms) / len(terms)
    note = (
        f"sMAPE form 100*mean(|a-p|/((|a|+|p|)/2)); skipped {skipped_both_zero} point(s) with |a|+|p|==0 "
        f"(out of {len(actual)} evaluated pairs)"
    )
    return MetricResult("sMAPE", v, len(terms), note)


def compute_all_metrics(actual: Sequence[float], predicted: Sequence[float]) -> dict[str, MetricResult]:
    return {
        "MAE": mae(actual, predicted),
        "RMSE": rmse(actual, predicted),
        "WAPE": wape(actual, predicted),
        "MAPE": mape(actual, predicted),
        "sMAPE": smape(actual, predicted),
    }
