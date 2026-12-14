# Phase 9.2 — Historical Analytics API

**Date:** 2026-12-14  
**Branch:** `feat/phase-3-2-historical-eda`  
**Status:** Read-only analytics endpoints added alongside existing forecasting API.

## 1. Objective
Provide dashboard-friendly, read-only access to actual Telangana state-level `energy_met` (MU) observations with daily listings and monthly/yearly aggregations, including coverage/missing-date transparency.

## 2. Implementation overview
- New service: `src/poweriq/api/services/analytics_service.py` (queries `ElectricityObservation` for `metric_name='energy_met'`, `geography_level='state'`, `district_id IS NULL`).
- New routes: `src/poweriq/api/routes/analytics.py` mounted under `/api/v1/analytics/energy/...` from `src/poweriq/api/main.py`. Existing forecast routes unchanged.

## 3. Endpoints
- `GET /api/v1/analytics/energy/daily?start_date=&end_date=`  
  Returns chronological actual observations `{date, energy_met, unit}` plus requested range, overall first/last available dates, count, and `missing_dates_in_range` (ISO dates). No imputation/fabrication; missing dates listed only.
- `GET /api/v1/analytics/energy/monthly?start_date=&end_date=`  
  Monthly buckets over the requested (or full available) range. Fields include `month`, `total_energy_met` (sum of available daily values, or null if none), `unit` (MU), `observed_days`, `expected_days` (calendar days in that month intersecting range), `coverage_percentage`, `is_complete`. Note: totals are sums of available observations only; missing days not imputed.
- `GET /api/v1/analytics/energy/yearly?start_date=&end_date=`  
  Same semantics as monthly, grouped by calendar year; partial edge years handled via `expected_days` within the requested range.
- `GET /api/v1/analytics/energy/availability`  
  Returns `metric_name`, `unit`, `first_available_date`, `last_available_date`, `total_observation_count`, `distinct_observation_dates`, `missing_calendar_dates_in_range` (full available span), `data_source_identifier` (e.g. `tgslcc_psp (state-level, district_id null)`).

## 4. Aggregation and missing-date semantics
- Daily: only rows present in DB are returned. Gaps are reported in `missing_dates_in_range`; they are never filled with zeros.
- Monthly/yearly totals = sum of available daily `energy_met` values in that period intersecting the requested range. `is_complete` is true only when `observed_days == expected_days` (>0). `coverage_percentage = observed_days/expected_days*100` when expected_days>0.
- Validation: invalid dates or `start_date > end_date` → HTTP 422.

## 5. Tests
- Automated API tests (mocked): `tests/test_api_analytics.py` covers daily/monthly/yearly/availability happy paths and invalid date-range handling. Full suite: `PYTHONPATH=src .venv/bin/python -m pytest -v` → **59 passed, 1 skipped, 2 warnings** (as of this phase).

## 6. Limitations
- Aggregations are computed from stored daily observations only; no backfill/imputation. No district-level or hourly endpoints. No “actual vs predicted history” endpoint unless prediction records are stored elsewhere (not implemented here).
- Live DB integration for these endpoints should be verified against the real PostgreSQL instance when available (not required for mocked unit tests).
