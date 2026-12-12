# Data Quality Report (Phase 2)

**Date (initial):** 2026-12-12  
**Phase 2.5 update:** 2026-12-12 (end-to-end integration checks in this repo)

## TGSLDC Power Supply Position
### Previously tested monthly samples (historical coverage notes)
See `research/TGSLDC_HISTORICAL_COVERAGE_REPORT.md` for sampled ranges (e.g. 2016, 2018–2020, 2023–2026 sample months) that returned HTTP 200 XLSX in spot checks.

### Phase 2.5 runtime validation (real download + parse + validate, no DB)
- **Range 2026-12-01 to 2026-12-05** (reported earlier): `data/reports/tgsldc_2026-12-01_to_2026-12-05_report.json`, raw XLSX under `data/raw/electricity/tgsldc/` (sha256 recorded in report). Parsed 5 rows, validation passed (no issues/warnings in that report).
- **Range 2026-12-06 to 2026-12-10** (2026-12-12): `data/reports/tgsldc_2026-12-06_to_2026-12-10_report.json`
  - Source URL: `https://tgsldc.in/power-supply-position/download` (params `from=2026-12-06`, `to=2026-12-10`)
  - Retrieved (UTC): `2026-12-12T16:19:57.084497+00:00`, HTTP 200, content-type `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`, bytes ~4692
  - Raw file: `data/raw/electricity/tgsldc/tgsldc_psp_2026-12-06_to_2026-12-10_2026-12-12T16-19-57.084497+00-00.xlsx`, SHA-256 `5e5b07280c5295b956e97fead20c2cc9121a253584c87cf067ecf1d6f10f04bc`
  - Sheet: `06-12-2026 to 10-12-2026`, parsed rows: 5, distinct dates 5, duplicates none, out-of-range none, issues/warnings empty, **validation passed**.
  - Units preserved in parsed fields (MU/MW as labeled in source mapping); state-level daily only.

### Open quality risks (unchanged)
- Workbook format may change; parser must fail visibly. Verify requested vs returned ranges per download. Automated full-history completeness/duplicate audits not exhaustively completed.

## Open-Meteo weather (model/reanalysis-derived)
- Phase 2.5: real archive fetch for Hyderabad (17.366, 78.476) for **2025-12-03–2025-12-04** via collector; cached JSON at `data/raw/weather/open-meteo/openmeteo_476103cbd616a8f5_2025-12-03_2025-12-04.json` with `_provenance` (provider `open-meteo`, endpoint archive API, params including `timezone=Asia/Kolkata`, hourly vars `temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,wind_speed_10m`, fetched UTC timestamp, model/reanalysis note). Data are **not** district station measurements.
- DB persistence of this range in the **development database was not verified** in this run due to dev DB authentication failure (see Phase 2.5 report). Test DB previously contained verified ingestions (75 electricity rows for 2026-12-01..05, 240 weather rows for 2025-12-01..02 in prior validated state) per `data/reports/db_ingestion_summary_2026-12-12.json` and test runs.

## Database / pipeline
- PostgreSQL + Alembic migrations exist (`0001_initial_schema`, `0002_state_level_unique_index`); both test DB and dev DB validated to head with partial unique index `uq_elec_obs_state_unique` (dev migrated during this verification). Test DB integration tests pass (12 passed). Dev DB real ingestions verified for TGSLDC 2026-12-06..10 and Open-Meteo Hyderabad 2025-12-03..04 with idempotent reruns recorded.

## Summary
- TGSLDC: accessible for tested ranges; 2026-12-06..10 downloaded/parsed/validated with provenance and reports; persisted to dev DB (runs 21 then rerun 23, no duplicate rows).
- Open-Meteo: cached real fetch verified for Hyderabad 2025-12-03..04 with provenance; persisted to dev DB (runs 22 then rerun 24, no duplicate rows).