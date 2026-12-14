"""Monthly aggregation of state-level energy_met (MU) from daily observations.

Rules:
- Use only actual daily observations (no imputation, no fabrication).
- Aggregate by calendar month (sum of observed daily values).
- Report completeness: complete only if observed_days == expected_calendar_days for that month.
- Incomplete months are flagged and must not be treated as full-month totals.
"""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from poweriq.forecasting.data import load_energy_met_state_series


@dataclass(frozen=True)
class MonthlyAggregate:
    year: int
    month: int  # 1-12
    month_start: date
    month_end: date
    observed_days: int
    expected_days: int
    coverage_pct: float
    is_complete: bool
    total_energy_met_mu: float | None  # None if no observations
    first_obs_date: date | None
    last_obs_date: date | None
    missing_dates: tuple[date, ...]


def _month_range(y: int, m: int) -> tuple[date, date]:
    last_day = calendar.monthrange(y, m)[1]
    return date(y, m, 1), date(y, m, last_day)


def build_monthly_aggregates(session: Session) -> list[MonthlyAggregate]:
    """Build monthly aggregates from all daily state-level energy_met observations."""
    points = load_energy_met_state_series(session)
    if not points:
        return []
    obs_map = {p.observation_date: float(p.value) for p in points}
    min_d = min(obs_map.keys())
    max_d = max(obs_map.keys())
    # iterate months from min_d to max_d
    out: list[MonthlyAggregate] = []
    y, m = min_d.year, min_d.month
    while (y < max_d.year) or (y == max_d.year and m <= max_d.month):
        ms, me = _month_range(y, m)
        expected = (me - ms).days + 1
        # collect observations in month
        obs_dates_in_month = []
        for dval, v in obs_map.items():
            if ms <= dval <= me:
                obs_dates_in_month.append(dval)
        obs_dates_in_month.sort()
        observed_days = len(obs_dates_in_month)
        missing: list[date] = []
        cur = ms
        while cur <= me:
            if cur not in obs_map:
                missing.append(cur)
            cur = cur.__class__.fromordinal(cur.toordinal() + 1) if False else (cur + __import__("datetime").timedelta(days=1))
        # simpler missing calc
        missing = [ms.__class__.fromordinal(ms.toordinal() + i) for i in range((me - ms).days + 1) if (ms.__class__.fromordinal(ms.toordinal() + i) not in obs_map)]
        # easier: recompute
        missing = []
        curd = ms
        from datetime import timedelta
        while curd <= me:
            if curd not in obs_map:
                missing.append(curd)
            curd += timedelta(days=1)
        if observed_days == 0:
            total = None
            first_obs = None
            last_obs = None
        else:
            total = float(sum(obs_map[d] for d in obs_dates_in_month))
            first_obs = obs_dates_in_month[0]
            last_obs = obs_dates_in_month[-1]
        coverage_pct = (observed_days / expected * 100.0) if expected > 0 else 0.0
        is_complete = observed_days == expected and expected > 0
        out.append(
            MonthlyAggregate(
                year=y,
                month=m,
                month_start=ms,
                month_end=me,
                observed_days=observed_days,
                expected_days=expected,
                coverage_pct=round(coverage_pct, 2),
                is_complete=is_complete,
                total_energy_met_mu=total,
                first_obs_date=first_obs,
                last_obs_date=last_obs,
                missing_dates=tuple(missing),
            )
        )
        # advance
        m += 1
        if m > 12:
            m = 1
            y += 1
    return out


def monthly_aggregates_to_dicts(aggs: list[MonthlyAggregate]) -> list[dict[str, Any]]:
    out = []
    for a in aggs:
        out.append({
            "year": a.year,
            "month": a.month,
            "month_str": f"{a.year:04d}-{a.month:02d}",
            "month_start": a.month_start.isoformat(),
            "month_end": a.month_end.isoformat(),
            "observed_days": a.observed_days,
            "expected_days": a.expected_days,
            "coverage_pct": a.coverage_pct,
            "is_complete": a.is_complete,
            "total_energy_met_mu": a.total_energy_met_mu,
            "first_obs_date": a.first_obs_date.isoformat() if a.first_obs_date else None,
            "last_obs_date": a.last_obs_date.isoformat() if a.last_obs_date else None,
            "missing_dates": [d.isoformat() for d in a.missing_dates],
        })
    return out
