"""Analytics service: read-only queries for historical energy_met data."""

from __future__ import annotations

import calendar
from datetime import date, timedelta
from typing import Any

from sqlalchemy import and_

from poweriq.storage.db import SessionLocal, get_engine
from poweriq.storage.models import ElectricityObservation


def _fetch_energy_met_range(session, start: date | None, end: date | None) -> list[tuple[date, float, str]]:
    q = session.query(ElectricityObservation).filter(
        and_(
            ElectricityObservation.metric_name == "energy_met",
            ElectricityObservation.geography_level == "state",
            ElectricityObservation.district_id.is_(None),
        )
    )
    if start is not None:
        q = q.filter(ElectricityObservation.observation_date >= start)
    if end is not None:
        q = q.filter(ElectricityObservation.observation_date <= end)
    q = q.order_by(ElectricityObservation.observation_date.asc())
    rows = q.all()
    return [(r.observation_date, float(r.value), str(r.unit)) for r in rows]


def _fetch_all_energy_met_dates(session) -> list[date]:
    q = session.query(ElectricityObservation.observation_date).filter(
        and_(
            ElectricityObservation.metric_name == "energy_met",
            ElectricityObservation.geography_level == "state",
            ElectricityObservation.district_id.is_(None),
        )
    ).order_by(ElectricityObservation.observation_date.asc())
    return [r[0] for r in q.all()]


class AnalyticsService:
    def get_daily(self, start_date: date | None, end_date: date | None) -> dict[str, Any]:
        engine = get_engine()
        session = SessionLocal(bind=engine)
        try:
            all_dates = _fetch_all_energy_met_dates(session)
            if not all_dates:
                return {
                    "observations": [],
                    "requested_start": start_date.isoformat() if start_date else None,
                    "requested_end": end_date.isoformat() if end_date else None,
                    "first_available_date": None,
                    "last_available_date": None,
                    "count": 0,
                    "missing_dates_in_range": [],
                }
            overall_first = all_dates[0]
            overall_last = all_dates[-1]
            req_start = start_date or overall_first
            req_end = end_date or overall_last
            if req_start > req_end:
                raise ValueError("start_date must be <= end_date")
            rows = _fetch_energy_met_range(session, req_start, req_end)
            observed_dates = {d for d, _, _ in rows}
            missing = []
            cur = req_start
            while cur <= req_end:
                if cur not in observed_dates:
                    missing.append(cur.isoformat())
                cur += timedelta(days=1)
            observations = [{"date": d.isoformat(), "energy_met": v, "unit": u} for d, v, u in rows]
            return {
                "observations": observations,
                "requested_start": req_start.isoformat(),
                "requested_end": req_end.isoformat(),
                "first_available_date": overall_first.isoformat(),
                "last_available_date": overall_last.isoformat(),
                "count": len(observations),
                "missing_dates_in_range": missing,
            }
        finally:
            session.close()

    def get_monthly(self, start_date: date | None, end_date: date | None) -> dict[str, Any]:
        engine = get_engine()
        session = SessionLocal(bind=engine)
        try:
            all_dates = _fetch_all_energy_met_dates(session)
            if not all_dates:
                return {"months": [], "note": "sum of available daily observations only; missing days not imputed"}
            overall_first = all_dates[0]
            overall_last = all_dates[-1]
            req_start = start_date or overall_first
            req_end = end_date or overall_last
            if req_start > req_end:
                raise ValueError("start_date must be <= end_date")
            rows = _fetch_energy_met_range(session, req_start, req_end)
            # group by month
            from collections import defaultdict
            buckets: dict[str, list[float]] = defaultdict(list)
            for d, v, u in rows:
                key = f"{d.year:04d}-{d.month:02d}"
                buckets[key].append(v)
            # build month list from req_start to req_end
            months_out = []
            y, m = req_start.year, req_start.month
            while (y < req_end.year) or (y == req_end.year and m <= req_end.month):
                month_start = date(y, m, 1)
                last_day = calendar.monthrange(y, m)[1]
                month_end = date(y, m, last_day)
                # clamp to range
                eff_start = max(month_start, req_start)
                eff_end = min(month_end, req_end)
                expected_days = (eff_end - eff_start).days + 1 if eff_end >= eff_start else 0
                key = f"{y:04d}-{m:02d}"
                obs_vals = buckets.get(key, [])
                observed_days = len(obs_vals)
                total = float(sum(obs_vals)) if obs_vals else None
                coverage = (observed_days / expected_days * 100.0) if expected_days > 0 else None
                is_complete = (expected_days > 0 and observed_days == expected_days)
                months_out.append({
                    "month": key,
                    "total_energy_met": total,
                    "unit": "MU",
                    "observed_days": observed_days,
                    "expected_days": expected_days,
                    "coverage_percentage": round(coverage, 2) if coverage is not None else None,
                    "is_complete": is_complete,
                })
                # next month
                m += 1
                if m > 12:
                    m = 1
                    y += 1
            return {"months": months_out, "note": "sum of available daily observations only; missing days not imputed"}
        finally:
            session.close()

    def get_yearly(self, start_date: date | None, end_date: date | None) -> dict[str, Any]:
        engine = get_engine()
        session = SessionLocal(bind=engine)
        try:
            all_dates = _fetch_all_energy_met_dates(session)
            if not all_dates:
                return {"years": [], "note": "sum of available daily observations only; missing days not imputed"}
            overall_first = all_dates[0]
            overall_last = all_dates[-1]
            req_start = start_date or overall_first
            req_end = end_date or overall_last
            if req_start > req_end:
                raise ValueError("start_date must be <= end_date")
            rows = _fetch_energy_met_range(session, req_start, req_end)
            from collections import defaultdict
            buckets: dict[int, list[float]] = defaultdict(list)
            for d, v, u in rows:
                buckets[d.year].append(v)
            years_out = []
            for y in range(req_start.year, req_end.year + 1):
                year_start = date(y, 1, 1)
                year_end = date(y, 12, 31)
                eff_start = max(year_start, req_start)
                eff_end = min(year_end, req_end)
                expected_days = (eff_end - eff_start).days + 1 if eff_end >= eff_start else 0
                obs_vals = buckets.get(y, [])
                observed_days = len(obs_vals)
                total = float(sum(obs_vals)) if obs_vals else None
                coverage = (observed_days / expected_days * 100.0) if expected_days > 0 else None
                is_complete = (expected_days > 0 and observed_days == expected_days)
                years_out.append({
                    "year": y,
                    "total_energy_met": total,
                    "unit": "MU",
                    "observed_days": observed_days,
                    "expected_days": expected_days,
                    "coverage_percentage": round(coverage, 2) if coverage is not None else None,
                    "is_complete": is_complete,
                })
            return {"years": years_out, "note": "sum of available daily observations only; missing days not imputed"}
        finally:
            session.close()

    def get_availability(self) -> dict[str, Any]:
        engine = get_engine()
        session = SessionLocal(bind=engine)
        try:
            all_dates = _fetch_all_energy_met_dates(session)
            if not all_dates:
                return {
                    "metric_name": "energy_met",
                    "unit": "MU",
                    "first_available_date": None,
                    "last_available_date": None,
                    "total_observation_count": 0,
                    "distinct_observation_dates": 0,
                    "missing_calendar_dates_in_range": [],
                    "data_source_identifier": "tgslcc_psp (state-level)",
                }
            overall_first = all_dates[0]
            overall_last = all_dates[-1]
            observed_set = set(all_dates)
            missing = []
            cur = overall_first
            while cur <= overall_last:
                if cur not in observed_set:
                    missing.append(cur.isoformat())
                cur += timedelta(days=1)
            return {
                "metric_name": "energy_met",
                "unit": "MU",
                "first_available_date": overall_first.isoformat(),
                "last_available_date": overall_last.isoformat(),
                "total_observation_count": len(all_dates),
                "distinct_observation_dates": len(all_dates),
                "missing_calendar_dates_in_range": missing,
                "data_source_identifier": "tgslcc_psp (state-level, district_id null)",
            }
        finally:
            session.close()
