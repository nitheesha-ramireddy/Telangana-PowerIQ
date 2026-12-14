# Phase 11.2 — Live Data Refresh & Next-Day Forecast Demo Readiness

**Date:** 2026-12-14  
**Branch:** `feat/phase-3-2-historical-eda`  
**Scope:** Demo-ready workflow to refresh TGSLDC `energy_met` (and related state-level daily metrics) into PostgreSQL, improve forecast freshness/metadata in API + dashboard, document usage. No model retraining, no historical data edits, no fabricated/missing-value imputation.

## 1) Existing data refresh architecture (as-is)

- **Collector:** `src/poweriq/collectors/tgsldc_collector.py` — downloads TGSLDC Power Supply Position XLSX via `download_tgsldc_xlsx` (range `from`/`to`, writes raw file under `data/raw/electricity/tgsldc/`).
- **Parser:** `src/poweriq/parsers/tgsldc_parser.py` — `parse_tgsldc_xlsx` extracts daily state rows (observed layout).
- **Validation:** `src/poweriq/validation/tgsldc_validation.py` — `validate_tgsldc_rows` checks duplicates, range issues, negative values for key non-negative fields, and reports missing dates in requested range (when range small).
- **Ingestion (DB):** `src/poweriq/storage/ingest_tgsldc.py` — `ingest_tgsldc_range` orchestrates download → parse → validate → persist into PostgreSQL. Uses `DataSource` `tgslcc_psp`, creates `IngestionRun`, inserts per-metric rows into `electricity_observations` (state, `district_id` NULL). **Idempotent** via unique constraint on `(data_source_id, observation_date, metric_name, district_id)`: existing rows are skipped; new non-null metric cells are inserted (with savepoint handling for integrity races).
- **CLI (existing):**
  - `scripts/fetch_tgsldc_range.py` — fetch + parse + validate, writes report JSON under `data/reports/` (no DB writes).
  - `scripts/run_ingestion.py tgsldc --from ... --to ...` — runs `ingest_tgsldc_range`, writes report JSON under `data/reports/`.

## 2) New / improved workflow (Phase 11.2)

### Script

- **`scripts/refresh_tgsldc_data.py`** (recommended for demo refresh)

Run from repo root with `PYTHONPATH=src` and a configured `.env` (or environment) providing `DATABASE_URL`.

**Examples:**

```bash
# Refresh an explicit range
PYTHONPATH=src python scripts/refresh_tgsldc_data.py --from 2026-12-15 --to 2026-12-20

# Default end = today (Asia/Kolkata); default start = latest energy_met date + 1 day (if DB has data)
PYTHONPATH=src python scripts/refresh_tgsldc_data.py

# Dry run (download + parse + validate + compute planned inserts/skips; no DB writes)
PYTHONPATH=src python scripts/refresh_tgsldc_data.py --from 2026-12-18 --to 2026-12-20 --dry-run
```

**Behavior highlights:**

- Default **`--to`**: current date in **Asia/Kolkata** (via `zoneinfo`).
- Default **`--from`**: if `energy_met` (state, district null) exists, `latest_date + 1 day`; otherwise falls back to 7 days before `--to`.
- Reuses existing collector/parser/validation and ingestion path (`ingest_tgsldc_range`) for real runs.
- **Idempotent:** rerunning the same range does not duplicate observations (existing unique key rows skipped).
- **No fabrication:** never inserts future-dated observations by choice of range; does not convert missing parsed values to zero; MU/MW preserved as in source mapping.
- Prints a summary including: requested range, downloaded file info, parsed counts, validation issues/warnings, planned/actual new metric observations and skipped-existing estimate/context, latest `energy_met` before/after, and whether DB was updated.
- Writes JSON reports under `data/reports/` (e.g. `refresh_tgsldc_*.json`, `refresh_tgsldc_dryrun_*.json`).
- **Dry run** performs download/parse/validate and reports planned changes without committing DB changes.

**Safety notes:**

- Do not commit `.env`, credentials, raw XLSX under `data/raw/`, or generated reports if they contain sensitive operational detail you do not want in git (repo ignores typical data dirs per project conventions).
- Logs avoid printing database credentials/URLs.

## 3) How idempotency works

- `electricity_observations` has a uniqueness constraint on `(data_source_id, observation_date, metric_name, district_id)`.
- During ingest, for each parsed row and each metric in `METRIC_MAP`, if a matching row exists the code **skips** it (no update).
- A savepoint is used around inserts to tolerate rare integrity conflicts without aborting the whole run.

## 4) How to check the latest observation

SQL (example):

```sql
SELECT MAX(observation_date) AS latest_energy_met
FROM electricity_observations
WHERE metric_name = 'energy_met'
  AND geography_level = 'state'
  AND district_id IS NULL;
```

Or via the refresh script output (`latest energy_met in DB before/after run`) and API `GET /api/v1/analytics/energy/availability` / forecast `latest`.

## 5) Forecast origin and target dates (current behavior)

Implemented in `src/poweriq/api/services/forecast_service.py` (`ForecastService.forecast_latest`):

1. Load all `energy_met` state-level points from DB (`load_energy_met_state_series`).
2. `latest_actual_observation_date = max(observation_date)`.
3. `forecast_origin_date = latest_actual_observation_date` (used as the origin for feature building via `build_features_for_prediction(obs, target_date)`).
4. `forecast_target_date = latest_actual_observation_date + 1 calendar day`.
5. Features are built strictly from available history (no imputation). If required lags/rolling windows are missing for that target, the API returns **422** with a clear message.
6. Model: committed Lasso pipeline (`models/forecasting/lasso_energy_met_pipeline.joblib` + metadata). **Not retrained** in this phase.

**Important:** “Forecast generated on 2026-12-20” does **not** mean the target is 2026-12-21 unless the latest actual observation is 2026-12-20. Target is always `latest_actual + 1 day`.

## 6) Freshness status (API + UI)

`GET /api/v1/forecast/latest` returns (among other fields):

- `latest_actual_observation_date`
- `forecast_origin_date`
- `forecast_date` (target)
- `forecast_generated_at_ist` (ISO timestamp in **Asia/Kolkata**)
- `data_freshness_status`: `fresh` | `delayed` (explicit rule below)
- `data_freshness_detail`: human-readable explanation

**Explicit rule (documented):** compare `latest_actual_observation_date` to **today in Asia/Kolkata** (`now().date()` in `Asia/Kolkata`).

- `fresh` if `latest_actual_observation_date >= today_ist - 1 day` (covers latest obs being today or yesterday relative to IST day).
- `delayed` if older than that (e.g. 2+ days behind). The detail string includes the age context.

This is based on **actual data availability**, not merely HTTP 200. If the database has no observations, forecast/latest returns an error (no “fresh” claim).

## 7) API changes (summary)

- `GET /api/v1/forecast/latest` response extended with: `latest_actual_observation_date`, `forecast_generated_at_ist`, `data_freshness_status`, `data_freshness_detail`. Existing fields retained (`forecast_date`, `forecast_origin_date`, `predicted_energy_consumption_mu`, `unit`, `model_name`, `model_version_or_config`, `forecast_horizon`, `data_availability_note`). Clients ignoring new fields remain compatible in practice; TypeScript clients updated in-repo.

## 8) Dashboard changes (summary)

- Forecast panel shows: latest actual date, origin, target, generated timestamp (IST), freshness status + detail, prediction, model info, disclaimer.
- Header includes **Refresh data & forecast** (re-fetches availability, forecast, monthly/yearly and reloads daily range as before).
- Copy clarifies prediction is an estimate and target depends on latest actual observation.

## 9) Test results (recorded)

- Frontend: `cd frontend && npm test && npm run build` — passing (see commit/PR notes in git history).
- Backend: `PYTHONPATH=src .venv/bin/python -m pytest -v` — **59 passed, 1 skipped, 2 warnings** (as of Phase 11.2 verification run).
- `git diff --check` — clean at commit points documented in git log.

## 10) Live verification notes

Perform live verification only when PostgreSQL and TGSLDC access are available:

1. Run `refresh_tgsldc_data.py` for an appropriate range (or default).
2. Confirm latest `energy_met` date via SQL or API availability.
3. Call `GET /api/v1/forecast/latest` and verify `forecast_origin_date == latest_actual_observation_date`, `forecast_date == latest_actual_observation_date + 1 day`.
4. Run frontend against backend; verify displayed dates/freshness and Refresh behavior.

If no new TGSLDC data exists, report “no new source observations available” — do not fabricate forecasts or observations.

## 11) Known limitations

- TGSLDC public export availability/timeliness is outside this repo; delays yield `delayed` freshness.
- Forecast requires sufficient historical lags/rolling windows in DB; large gaps can cause 422 until data coverage is adequate.
- No automatic scheduled refresh in this phase (manual CLI).
- `refresh_tgsldc_data.py` downloads each requested period once per run: it performs a single download/parse/validate pass, uses that result for summary and (on real ingest) passes it into `ingest_tgsldc_range` to persist without re-downloading.

## 12) Verification addendum (Phase 11.2.1, 2026-12-14)

### Download-once behavior
- `scripts/refresh_tgsldc_data.py` performs a single download/parse/validate for the requested range, then reuses the result for dry-run summary and for real ingest (passed into `ingest_tgsldc_range`) to avoid a second download. `src/poweriq/storage/ingest_tgsldc.py` supports optional preloaded `download_meta`, `parsed_rows`, and `validation`.

### Dry-run verification (real DB, no writes)
- Command (example): `PYTHONPATH=src python scripts/refresh_tgsldc_data.py --from 2026-12-08 --to 2026-12-10 --dry-run` (with `.env`/`DATABASE_URL` set).
- Observed: single download of the XLSX for the range, parse/validation completed, planned **0** new metric-observations and **45** skipped (already present), latest `energy_met` unchanged, report written under `data/reports/` (temporary; not committed), **no DB writes**.

### Controlled live refresh (idempotent)
- Command: same range `--from 2026-12-08 --to 2026-12-10` (real ingest, single download path).
- Observed: ingest status `success`, `accepted_inserts_attempted == 0`, latest `energy_met` remained **2026-12-10**. No historical rows modified (idempotent via existing unique constraints). Temporary report file removed after verification (not committed).

### Live API verification (real backend + PostgreSQL)
- Started FastAPI with real `.env`/DB, called `GET /api/v1/forecast/latest`:
  - `latest_actual_observation_date`: `2026-12-10`
  - `forecast_origin_date`: `2026-12-10`
  - `forecast_date`: `2026-12-11` (origin + 1 day)
  - `forecast_generated_at_ist`: present (Asia/Kolkata ISO timestamp)
  - `data_freshness_status`: `delayed`
  - `data_freshness_detail`: explains latest is 2026-12-10 vs IST today at verification time (stale relative to “recent” rule)
- Called `GET /api/v1/analytics/energy/availability`: `last_available_date` `2026-12-10`, missing calendar dates include `2022-02-14`, `2022-07-23` (unchanged).

### Frontend
- `npm test` and `npm run build` pass with updated forecast UI (latest actual/origin/target/generated IST, freshness, Refresh). Full interactive browser walkthrough not re-recorded in this addendum beyond automated checks; recommended manual verification: run backend+frontend, confirm panels and Refresh refetch.

### What was verified vs mocked
- **Verified against real TGSLDC + real PostgreSQL (local):** dry-run behavior on a real range, controlled idempotent refresh (no new inserts, single download), live `/api/v1/forecast/latest` and `/api/v1/analytics/energy/availability` responses from real DB/model files.
- **Mocked/automated only:** unit/integration test suites (backend/frontend) use mocks/fixtures as designed; no new TGSLDC rows were introduced by verification other than an IngestionRun record from the controlled refresh attempt context? (the controlled run inserted 0 metric rows; it may have created/updated run bookkeeping per existing ingest behavior — historical `electricity_observations` values/dates were not changed.)

### Unavailable source / stale data notes
- If TGSLDC download fails, `refresh_tgsldc_data.py`/ingest will error and report failure (no partial silent success). Stale data is surfaced via `data_freshness_status='delayed'` and detail in forecast API/UI.
