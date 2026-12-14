"""Leakage-safe feature engineering for daily energy_met one-day-ahead forecasting."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class FeatureRow:
    forecast_origin_date: date  # t-1 (last observed date used)
    target_date: date  # t
    target_actual: float | None
    features: dict[str, float | int | None]
    eligible: bool
    ineligible_reason: str | None
    split: str | None  # train/validation/test or None if outside


LAG_DAYS = [1, 2, 3, 7, 14, 21, 28]
ROLLING_WINDOWS = [3, 7, 14, 28]  # means
ROLLING_STD_WINDOWS = [7, 14]  # stds


def _cyclical_encode(value: int, period: int) -> tuple[float, float]:
    angle = 2.0 * np.pi * (value / period)
    return float(np.sin(angle)), float(np.cos(angle))


def build_feature_rows(obs: dict[date, float], splits: dict[str, tuple[date, date]]) -> list[FeatureRow]:
    """Build feature rows for all possible target dates t where t-1 exists (forecast origin).

    A row is eligible only if:
    - target_date t has an actual observation in obs (we need target for supervised learning/eval)
    - all required lag calendar dates exist in obs
    - all required rolling window calendar dates exist in obs (complete consecutive calendar window)
    """
    if not obs:
        return []
    min_obs_date = min(obs.keys())
    max_obs_date = max(obs.keys())

    rows: list[FeatureRow] = []
    # Iterate all dates from min_obs_date+1 to max_obs_date as potential targets t
    # because we need t-1 to exist as origin
    t = min_obs_date + timedelta(days=1)
    while t <= max_obs_date:
        origin = t - timedelta(days=1)
        # origin must exist (it does by construction of t starting at min_obs_date+1, but be safe)
        if origin not in obs:
            t += timedelta(days=1)
            continue
        target_actual = obs.get(t)  # may be None if t not observed (gap)
        # Determine split
        split_name = None
        for sname, (sstart, send) in splits.items():
            if sstart <= t <= send:
                split_name = sname
                break

        # Check eligibility: target must exist AND all lags/rollings must have all required dates
        reasons: list[str] = []
        if target_actual is None:
            reasons.append(f"missing target actual for {t.isoformat()}")

        # Lag features: need exact calendar dates t-1..t-k
        lag_vals: dict[str, float | None] = {}
        for lag in LAG_DAYS:
            dlag = t - timedelta(days=lag)
            if dlag not in obs:
                reasons.append(f"missing lag_{lag} date {dlag.isoformat()}")
                lag_vals[f"lag_{lag}"] = None
            else:
                lag_vals[f"lag_{lag}"] = float(obs[dlag])

        # Rolling means: need all dates in window [t-window .. t-1] (consecutive calendar days, all must exist)
        roll_means: dict[str, float | None] = {}
        for w in ROLLING_WINDOWS:
            window_dates = [t - timedelta(days=i) for i in range(w, 0, -1)]  # t-w, ..., t-1
            missing = [d for d in window_dates if d not in obs]
            if missing:
                reasons.append(f"rolling_mean_{w} missing {len(missing)} dates (e.g. {missing[0].isoformat()})")
                roll_means[f"rolling_mean_{w}"] = None
            else:
                vals = [obs[d] for d in window_dates]
                roll_means[f"rolling_mean_{w}"] = float(sum(vals) / len(vals))

        # Rolling stds
        roll_stds: dict[str, float | None] = {}
        for w in ROLLING_STD_WINDOWS:
            window_dates = [t - timedelta(days=i) for i in range(w, 0, -1)]
            missing = [d for d in window_dates if d not in obs]
            if missing:
                reasons.append(f"rolling_std_{w} missing {len(missing)} dates")
                roll_stds[f"rolling_std_{w}"] = None
            else:
                vals = np.array([obs[d] for d in window_dates], dtype=float)
                roll_stds[f"rolling_std_{w}"] = float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0

        # Calendar features (based on target_date t, known in advance)
        dow = t.weekday()  # Monday=0
        dom = t.day
        month = t.month
        quarter = (month - 1) // 3 + 1
        doy = t.timetuple().tm_yday
        is_weekend = 1 if dow >= 5 else 0
        dow_sin, dow_cos = _cyclical_encode(dow, 7)
        month_sin, month_cos = _cyclical_encode(month - 1, 12)  # 0..11
        doy_sin, doy_cos = _cyclical_encode(doy - 1, 366)  # approx

        # Trend: time index based on days since min_obs_date
        time_index = (t - min_obs_date).days

        features: dict[str, float | int | None] = {
            **lag_vals,
            **roll_means,
            **roll_stds,
            "dow": dow,
            "dow_sin": dow_sin,
            "dow_cos": dow_cos,
            "dom": dom,
            "month": month,
            "month_sin": month_sin,
            "month_cos": month_cos,
            "quarter": quarter,
            "doy": doy,
            "doy_sin": doy_sin,
            "doy_cos": doy_cos,
            "is_weekend": is_weekend,
            "time_index": time_index,
        }

        eligible = len(reasons) == 0
        ineligible_reason = "; ".join(reasons) if reasons else None

        rows.append(
            FeatureRow(
                forecast_origin_date=origin,
                target_date=t,
                target_actual=float(target_actual) if target_actual is not None else None,
                features=features,
                eligible=eligible,
                ineligible_reason=ineligible_reason,
                split=split_name,
            )
        )
        t += timedelta(days=1)

    return rows


def build_features_for_prediction(obs: dict, target_date: date) -> dict:
    """Build feature dict for a single target_date (prediction time). No imputation; all required calendar dates must exist in obs."""
    if not obs:
        raise ValueError("obs is empty")
    min_obs_date = min(obs.keys())
    origin = target_date - timedelta(days=1)
    if origin not in obs:
        raise ValueError(f"forecast origin {origin.isoformat()} not in observed data")
    reasons: list[str] = []
    lag_vals: dict[str, float] = {}
    for lag in LAG_DAYS:
        dlag = target_date - timedelta(days=lag)
        if dlag not in obs:
            reasons.append(f"missing lag_{lag} date {dlag.isoformat()}")
        else:
            lag_vals[f"lag_{lag}"] = float(obs[dlag])
    roll_means: dict[str, float] = {}
    for w in ROLLING_WINDOWS:
        window_dates = [target_date - timedelta(days=i) for i in range(w, 0, -1)]
        missing = [d for d in window_dates if d not in obs]
        if missing:
            reasons.append(f"rolling_mean_{w} missing {len(missing)} dates (e.g. {missing[0].isoformat()})")
        else:
            vals = [obs[d] for d in window_dates]
            roll_means[f"rolling_mean_{w}"] = float(sum(vals) / len(vals))
    roll_stds: dict[str, float] = {}
    for w in ROLLING_STD_WINDOWS:
        window_dates = [target_date - timedelta(days=i) for i in range(w, 0, -1)]
        missing = [d for d in window_dates if d not in obs]
        if missing:
            reasons.append(f"rolling_std_{w} missing {len(missing)} dates")
        else:
            vals = np.array([obs[d] for d in window_dates], dtype=float)
            roll_stds[f"rolling_std_{w}"] = float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0
    if reasons:
        raise ValueError("; ".join(reasons))
    dow = target_date.weekday()
    dom = target_date.day
    month = target_date.month
    quarter = (month - 1) // 3 + 1
    doy = target_date.timetuple().tm_yday
    is_weekend = 1 if dow >= 5 else 0
    dow_sin, dow_cos = _cyclical_encode(dow, 7)
    month_sin, month_cos = _cyclical_encode(month - 1, 12)
    doy_sin, doy_cos = _cyclical_encode(doy - 1, 366)
    time_index = (target_date - min_obs_date).days
    features = {
        **lag_vals, **roll_means, **roll_stds,
        "dow": dow, "dow_sin": dow_sin, "dow_cos": dow_cos,
        "dom": dom, "month": month, "month_sin": month_sin, "month_cos": month_cos,
        "quarter": quarter, "doy": doy, "doy_sin": doy_sin, "doy_cos": doy_cos,
        "is_weekend": is_weekend, "time_index": time_index,
    }
    return {"forecast_origin_date": origin, "target_date": target_date, "features": features}
