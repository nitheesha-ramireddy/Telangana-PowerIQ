"""Load and validate energy_met (MU) state-level series from Postgres (read-only)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Iterable

from sqlalchemy import and_
from sqlalchemy.orm import Session

from poweriq.storage.models import ElectricityObservation


@dataclass(frozen=True)
class EnergyMetPoint:
    observation_date: date
    value: float
    unit: str


def load_energy_met_state_series(session: Session) -> list[EnergyMetPoint]:
    """Load all state-level energy_met rows ordered by date (ascending).

    Filters: metric_name='energy_met', district_id IS NULL, geography_level='state'.
    Does not modify the database.
    """
    rows = (
        session.query(ElectricityObservation)
        .filter(
            and_(
                ElectricityObservation.metric_name == "energy_met",
                ElectricityObservation.district_id.is_(None),
                ElectricityObservation.geography_level == "state",
            )
        )
        .order_by(ElectricityObservation.observation_date.asc())
        .all()
    )
    out: list[EnergyMetPoint] = []
    for r in rows:
        out.append(
            EnergyMetPoint(
                observation_date=r.observation_date,
                value=float(r.value),
                unit=str(r.unit),
            )
        )
    return out


def validate_energy_met_series(points: Iterable[EnergyMetPoint]) -> dict:
    """Validate series: unit MU, ascending dates, no duplicate dates, non-empty.

    Returns a dict summary. Raises ValueError on fatal issues.
    """
    pts = list(points)
    if not pts:
        raise ValueError("No energy_met state-level observations found.")

    units = {p.unit for p in pts}
    if units != {"MU"}:
        raise ValueError(f"Expected unit(s) {{'MU'}}, found: {sorted(units)}")

    dates_seen: set[date] = set()
    prev: date | None = None
    for p in pts:
        if p.observation_date in dates_seen:
            raise ValueError(f"Duplicate observation_date found: {p.observation_date}")
        dates_seen.add(p.observation_date)
        if prev is not None and p.observation_date <= prev:
            raise ValueError(
                f"Dates not strictly ascending after validation step: {prev} -> {p.observation_date}"
            )
        prev = p.observation_date

    # Check ascending by sorting check already implicit; double-check order
    for i in range(1, len(pts)):
        if pts[i].observation_date <= pts[i - 1].observation_date:
            raise ValueError("Series is not in ascending order by observation_date.")

    return {
        "count": len(pts),
        "min_date": pts[0].observation_date.isoformat(),
        "max_date": pts[-1].observation_date.isoformat(),
        "unit": "MU",
        "duplicate_dates": 0,
        "known_global_gaps_present_check": {
            "2022-02-14": (date(2022, 2, 14) in dates_seen),
            "2022-07-23": (date(2022, 7, 23) in dates_seen),
        },
    }
