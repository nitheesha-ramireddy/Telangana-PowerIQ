# Telangana PowerIQ

Research-oriented platform for Telangana **state-level daily electricity analytics and forecasting** (TGSLDC Power Supply Position). It provides historical analytics APIs/UI, a **daily next-day `energy_met` (MU) forecast** (Lasso pipeline), and a separate **monthly total forecast** (Seasonal Naive lag 12 over complete months). This is a research/prototype system, not real-time grid monitoring or billing.

## Current scientifically supported scope (important)
- **Electricity (verified public sources):** Telangana **state-level daily** Power Supply Position data via TGSLDC public export (XLSX). **No public district-wise hourly electricity demand** was found in Phase 1 research.
- **Weather:** Open-Meteo Historical Weather API (model/reanalysis-derived). Data are **not** direct district weather-station measurements and are **not** used in the committed daily Lasso forecast.
- **District coordinates:** Only **Hyderabad** has a verified representative coordinate recorded (`src/poweriq/config/districts.py`, source documented in `research/DISTRICT_COORDINATE_SOURCES.md`). Other districts are **unverified** (coordinates null); collectors must not fabricate them.

## Repository layout (key parts)
- `research/` — Phase reports, audits, EDA, forecasting methodology/results, and verification notes.
- `docs/academic_handover/` — Academic report handover guides and documentation index (start at `PROJECT_HANDOVER_GUIDE.md`).
- `src/poweriq/` — collectors, parsers, validation, storage, API, and forecasting code.
- `scripts/` — data fetch/ingestion/refresh utilities (see README sections below).
- `frontend/` — React + TypeScript + Vite dashboard.
- `data/raw/`, `data/processed/`, `data/reports/` — local data artifacts (gitignored).
- `migrations/` — Alembic migrations (PostgreSQL).

## Prerequisites
- Python 3.11+ (project metadata); development tested with a local venv (e.g. Python 3.14 in this workspace).
- For DB features: PostgreSQL (project targets PostgreSQL + SQLAlchemy/Alembic/psycopg). SQLite is **not** a supported substitute for the intended architecture.

## Setup
```bash
cd /path/to/Telangana-PowerIQ
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```
(Or use `uv venv` / `uv pip install -e ".[dev]"` if available.)

## Environment
Copy `.env.example` to `.env` and set:
- `DATABASE_URL` (e.g. `postgresql+psycopg://USER:PASSWORD@HOST:5432/telangana_poweriq`)
- Optional TGSLDC/Open-Meteo overrides as documented in `.env.example`

**Never commit `.env` or credentials.**

## PostgreSQL (notes)
- Install and start PostgreSQL, create a dedicated dev database and user.
- Run migrations: `alembic upgrade head`
- In some local setups (e.g. peer auth), you may need to configure `pg_hba.conf` or use password auth; ensure `DATABASE_URL` matches.

## TGSLDC (state-level daily)
Fetch, parse, validate a date range and write a JSON report (no DB):
```bash
PYTHONPATH=src python scripts/fetch_tgsldc_range.py --from 2026-12-01 --to 2026-12-05 --out data/raw/electricity/tgsldc --reports-dir data/reports
```
Ingest into PostgreSQL (downloads/parses/validates/persists, idempotent):
```bash
PYTHONPATH=src python scripts/run_ingestion.py tgsldc --from 2026-12-01 --to 2026-12-05
```
**Demo-ready refresh (Phase 11.2):** use `scripts/refresh_tgsldc_data.py` for a guided refresh (defaults to latest `energy_met` + 1 day through today in Asia/Kolkata, prints summary, supports `--dry-run`). See `research/forecasting/PHASE_11_2_LIVE_DATA_REFRESH.md`.
```bash
PYTHONPATH=src python scripts/refresh_tgsldc_data.py --from 2026-12-15 --to 2026-12-20
PYTHONPATH=src python scripts/refresh_tgsldc_data.py --dry-run
```
Raw XLSX files are stored under `data/raw/electricity/tgsldc/` (gitignored). Reports under `data/reports/`.

## Open-Meteo (weather, model/reanalysis-derived)
Ingest Hyderabad only (verified coords) into PostgreSQL (cached API calls, idempotent):
```bash
PYTHONPATH=src python scripts/run_ingestion.py openmeteo-hyderabad --start 2025-12-01 --end 2025-12-02
```
Cached JSON under `data/raw/weather/open-meteo/`. Only Hyderabad is supported until more district coordinates are verified.

## Tests
Set up a dedicated PostgreSQL test database and `TEST_DATABASE_URL` in `.env` (must differ from `DATABASE_URL`). Integration tests are skipped if `TEST_DATABASE_URL` is unset/unreachable or equals `DATABASE_URL`.
```bash
PYTHONPATH=src pytest -v
```

## Known limitations
- No public district-wise hourly electricity demand datasets identified; do not fabricate or derive district hourly electricity from state totals.
- TGSLDC public export is daily/state-level; historical depth/continuity must be verified per range (see `research/TGSLDC_HISTORICAL_COVERAGE_REPORT.md`).
- Forecasts are one-day-ahead estimates from a committed Lasso pipeline; target date is `latest actual observation date + 1 day`. See `research/forecasting/PHASE_11_2_LIVE_DATA_REFRESH.md`.

## Notes
Forecasting API and React dashboard exist for research/demo use. Includes a separate **monthly total forecast** (`GET /api/v1/forecast/monthly`, Seasonal Naive lag-12 over complete months) in addition to the daily next-day Lasso forecast. For academic/report writing guidance, see `docs/academic_handover/` (start with `PROJECT_HANDOVER_GUIDE.md`). Do not treat forecasts as real-time operations or replace documented models without following the project evaluation workflow.
