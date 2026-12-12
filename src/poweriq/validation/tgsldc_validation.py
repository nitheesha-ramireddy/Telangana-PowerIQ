"""Validation helpers for TGSLDC parsed daily rows."""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timedelta
from typing import Any


def validate_tgsldc_rows(
    rows: list[dict[str, Any]],
    requested_from: str | None = None,
    requested_to: str | None = None,
) -> dict[str, Any]:
    """Validate parsed TGSLDC rows. Returns a report dict (does not mutate rows)."""
    issues: list[str] = []
    warnings: list[str] = []

    dates: list[date] = []
    for i, r in enumerate(rows):
        ds = r.get("observation_date")
        if not ds:
            issues.append(f"row {i}: missing observation_date")
            continue
        try:
            d = datetime.fromisoformat(str(ds)).date()
        except ValueError:
            issues.append(f"row {i}: invalid observation_date {ds!r}")
            continue
        dates.append(d)

    # duplicates
    counts = Counter(dates)
    dupes = [str(d) for d, c in counts.items() if c > 1]
    if dupes:
        issues.append(f"duplicate observation_date(s): {sorted(dupes)[:20]}{'...' if len(dupes) > 20 else ''}")

    # range check
    out_of_range: list[str] = []
    if requested_from and requested_to:
        rf = datetime.fromisoformat(requested_from).date()
        rt = datetime.fromisoformat(requested_to).date()
        for d in dates:
            if d < rf or d > rt:
                out_of_range.append(str(d))
        if out_of_range:
            issues.append(f"dates outside requested range [{requested_from}, {requested_to}]: {sorted(set(out_of_range))[:20]}")

        # missing dates (only if range is small/reasonable)
        if rf <= rt and (rt - rf).days <= 370:
            expected = set()
            cur = rf
            while cur <= rt:
                expected.add(cur)
                cur += timedelta(days=1)
            missing = sorted(expected - set(dates))
            if missing:
                warnings.append(f"missing dates in requested range ({len(missing)}): {[str(x) for x in missing[:30]]}{'...' if len(missing) > 30 else ''}")

    # basic numeric sanity (non-negative checks for some fields)
    non_neg_fields = [
        "energy_required_mu",
        "energy_met_mu",
        "genco_thermal_mu",
        "genco_hydel_mu",
        "genco_total_mu",
        "grand_total_mu",
    ]
    for i, r in enumerate(rows):
        for fname in non_neg_fields:
            v = r.get(fname)
            if v is not None and isinstance(v, (int, float)) and v < 0:
                issues.append(f"row {i} date={r.get('observation_date')}: {fname} negative ({v})")

    return {
        "row_count": len(rows),
        "distinct_dates": len(set(dates)),
        "duplicates": dupes,
        "out_of_range_dates": sorted(set(out_of_range)) if requested_from and requested_to else [],
        "issues": issues,
        "warnings": warnings,
        "passed": len(issues) == 0,
    }
