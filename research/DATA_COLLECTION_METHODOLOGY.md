# Data Collection Methodology (Phase 2)

**Date:** 2026-12-12  
**Status:** Describes intended methodology and what was verified so far. Implementation may be partial at time of writing; see `PHASE_2_IMPLEMENTATION_REPORT.md`.

## Principles
- Only publicly accessible, lawful endpoints/pages used. No login/CAPTCHA bypass.
- Raw downloads preserved immutably; parsed/normalized data stored separately.
- Provenance recorded for every fetch (URL, parameters, timestamps, file refs/hashes where implemented).
- No fabrication, no synthetic “real” data in production stores.

## A) TGSLDC Power Supply Position (electricity, state-level, daily)
1. **Source:** `https://tgsldc.in/power-supply-position/` and export endpoint `https://tgsldc.in/power-supply-position/download?from=YYYY-MM-DD&to=YYYY-MM-DD` (observed).
2. **Verification (done in Phase 2 investigation):** Multiple monthly ranges tested (see `TGSLDC_HISTORICAL_COVERAGE_REPORT.md`). Endpoint returned XLSX for tested ranges (2016/2018/2019/2020/2023–2026 samples). Workbook has a sheet named by range with header rows and daily data rows (observed columns documented in Data Dictionary).
3. **Planned collector behavior (target design):**
   - Configurable date ranges (env/config). Support chunking by month/range as needed.
   - HTTP GET with timeouts and retries (bounded), User-Agent identification, respectful pacing.
   - Validate response status and content-type (`application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` or XLSX magic) before saving.
   - Save raw `.xlsx` to `data/raw/electricity/tgsldc/` with deterministic naming including range and fetch timestamp/hash.
   - Parse with `openpyxl`/`pandas`; normalize column names to a stable schema; preserve original units.
   - **Do not** infer hourly values from daily; **do not** create district rows from state totals.
   - Idempotent ingestion keyed by (source, date, metric identity) with duplicate detection.
4. **Known risks:** Workbook layout changes, silent partial content, server availability. Parser must fail visibly on unexpected schema.

## B) Open-Meteo Historical Weather API (weather, hourly, per district)
1. **Source:** `https://archive-api.open-meteo.com/v1/archive` (Open-Meteo Historical Weather API). Timezone `Asia/Kolkata`.
2. **District coordinates:** Maintain a curated list of 33 Telangana districts with representative lat/lon and `coordinate_source` in config/DB (to be populated carefully; **no invented coordinates**). Phase 1 tested Hyderabad and Nizamabad examples.
3. **Initial variables (verified in Phase 1 tests):** `temperature_2m`, `apparent_temperature`, `relative_humidity_2m`, `precipitation`, `wind_speed_10m`. Only collect supported/verified variables unless expanded with documentation.
4. **Planned collector behavior (target design):**
   - For each district and date range, request hourly variables; chunk by range if API limits require.
   - Cache raw JSON responses under `data/raw/weather/open-meteo/` with provenance (params, fetched_at).
   - Respect rate limits; implement retries with backoff on transient errors (429/5xx/network).
   - Store parsed hourly observations with `model_provenance` clearly stating model/reanalysis-derived data (not station measurements).
   - Idempotent upserts by (district_id, observation_time, variable_name).
5. **Disclosure:** Open-Meteo data are model/reanalysis-derived; documentation and UI/reporting must state this explicitly.

## C) Storage and migrations
- Target: PostgreSQL + SQLAlchemy + Alembic (if available). Migrations are the schema authority; production code must not rely on ad-hoc `create_all` as the final mechanism.
- If PostgreSQL is unavailable, setup requirements must be documented (no silent swap to another DB engine for the intended architecture).

## D) Validation and reporting
- Reusable validators for electricity and weather (types, ranges, duplicates, missingness, timezone/unit checks). Suspicious rows are **flagged**, not silently dropped; raw data retained.