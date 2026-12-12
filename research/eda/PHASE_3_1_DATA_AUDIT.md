# Phase 3.1 — Data Audit (Read-only)

**Date:** 2026-12-12  
**Branch:** `feat/phase-3-eda` (created from `feat/data-ingestion-pipeline`)  
**Database:** PostgreSQL `telangana_poweriq` (development), accessed read-only for this audit (transaction rolled back). Credentials not recorded here.

## Scope and constraints (enforced)
- Read-only DB access; no inserts/updates/deletes/schema changes/migrations run for analysis.
- No ML/forecasting/APIs/frontend work. No fabrication of missing records or coordinates.
- Electricity: Telangana **state-level daily** only (TGSLDC). **MW vs MU preserved** (not interchangeable).
- Weather: Open-Meteo **model/reanalysis-derived** for **Hyderabad only** (verified coords). Not statewide weather and not station observations.

## Branch and working tree (at audit time)
- Branch: `feat/phase-3-eda`
- Working tree: contains new `research/eda/*`, `reports/eda/figures/*`, dev deps added to `pyproject.toml`, and any generated files listed in commit plan (no `.env`, no raw dumps committed).

## Database connection (verified)
- Connected via `DATABASE_URL` to `telangana_poweriq` (localhost:5433). A read-only transaction (`BEGIN READ ONLY` / rollback) was used for audit queries.

## Summary of findings (high level)
1. **Electricity (TGSLDC, state daily):** 150 rows covering **2026-12-01 through 2026-12-10** (10 dates), 15 metrics per date, all `geography_level='state'`, `district_id` NULL. No duplicates, no NULLs in key columns in audited set, no negative values observed. Units: MU for energy/source/group totals and reversible pump consumption; MW for `demand_unrestricted_peak` and `demand_deficit_surplus` (both observed as 0.0 in this range).
2. **Weather (Open-Meteo, Hyderabad hourly):** 480 rows covering **2025-12-01 00:00:00+05:30 through 2025-12-04 23:00:00+05:30** (4 calendar dates in IST representation), 5 variables × 24 hours × 4 days, all for Hyderabad (lat 17.366, lon 78.476, verified). No duplicates, no NULLs in audited key fields. Timestamps stored timezone-aware (+05:30). Provenance indicates model/reanalysis-derived.
3. **Overlap:** **No date overlap** between electricity (Dec 2026 window) and weather (early Dec 2025 window). Joining/aggregating is not meaningful for relationship analysis with current data.
4. **Data volume is small** (10 daily electricity points, 4 days of hourly weather for one location). Any statistical/visual patterns are illustrative only; do not generalize.

## Artifacts produced (this phase)
- `research/eda/ELECTRICITY_DATA_PROFILE.md`
- `research/eda/WEATHER_DATA_PROFILE.md`
- `research/eda/DATA_OVERLAP_ANALYSIS.md`
- Figures: `reports/eda/figures/electricity_energy_metrics_mu.png`, `reports/eda/figures/electricity_peak_demand_mw.png`, `reports/eda/figures/weather_temperature_hourly.png` (generated from current DB contents)

## What cannot be concluded
- No causal or predictive conclusions. No seasonal/yearly claims (insufficient range). No statewide weather inference from Hyderabad. No district-level electricity analysis (not present).
