# Phase 10.2 — Live API Failure Investigation (HTTP 500s)

**Date:** 2026-12-14  
**Branch:** `feat/phase-3-2-historical-eda`  
**Scope:** Investigate and fix reported HTTP 500s for selected FastAPI endpoints in the local startup/browser session. No data/model changes; API contracts preserved.

## 1) Summary of reported symptoms (from session context)

Observed during a local run (per prior notes / investigation):
- `GET /api/v1/forecast/health` → **200** (model loaded)
- `GET /api/v1/forecast/latest` → **500**
- `GET /api/v1/forecast/model` → **200**
- `GET /api/v1/analytics/energy/availability` → **500**
- `GET /api/v1/analytics/energy/monthly` → **500**
- `GET /api/v1/analytics/energy/yearly` → **500**
- `GET /` and `GET /health` → **404** (expected if not defined)

This document records reproduction, root cause analysis, the applied fix, and post-fix verification.

## 2) Environment / commands used

- Repository root: `/home/nitheesha/Telangana-PowerIQ`
- Backend start (example): `PYTHONPATH=src .venv/bin/python -m uvicorn poweriq.api.main:app --host 127.0.0.1 --port 8000`
- Frontend proxy: `frontend/vite.config.ts` proxies `/api` to `http://127.0.0.1:8000` (no backend code change required for proxy).
- Database URL is read from environment variable `DATABASE_URL` (PostgreSQL). A local `.env` file exists in repo root (not committed / not printed).

## 3) Reproduction steps

1. Started uvicorn from repo root with `PYTHONPATH=src`.
2. Issued HTTP requests to the endpoints listed above.
3. Observed 500 responses for forecast/latest and all three analytics endpoints while forecast/health and forecast/model returned 200 (see server logs captured under `/tmp/backend_10_2fix*.log` during investigation).

Key observation: forecast/health only loads model artifacts from disk and does **not** query the database; forecast/model loads metadata/artifacts only. Forecast/latest and all analytics endpoints require database access via `poweriq.storage.db.get_engine()`.

## 4) Root cause

**Primary root cause:** the API process did **not** load environment variables from the repository `.env` file. As a result, `DATABASE_URL` was unset in the uvicorn process environment, causing `get_engine()` → `get_database_url()` to raise:

`RuntimeError: DATABASE_URL is not set. Set it to a PostgreSQL URL, ...`

This exception propagated in:
- `poweriq.api.services.forecast_service.ForecastService.forecast_latest()` (calls `get_engine()` to read recent observations)
- `poweriq.api.services.analytics_service.AnalyticsService` methods that query the DB (`get_daily`, `get_monthly`, `get_yearly`, `get_availability`)

Because the running server had no `.env` auto-loading, DB-backed endpoints returned HTTP 500. Endpoints that do not require DB (forecast/health model-file checks, forecast/model metadata load) continued to work, matching the reported mixed symptom pattern.

**Secondary notes (verified, not the cause of these 500s):**
- Route/service method naming is consistent: `GET /api/v1/forecast/latest` calls `ForecastService.forecast_latest()` (correct).
- Analytics route handlers correctly pass `start_date`/`end_date` query params into service methods.
- No changes were needed to SQLAlchemy models, forecasting feature logic, model artifacts, or API response contracts.

## 5) Fix applied (minimal, safe)

**File changed:** `src/poweriq/api/main.py`

- Added best-effort loading of `.env` from the repository root at API startup using `python-dotenv` (`load_dotenv(repo_root / ".env")`).
- This ensures `DATABASE_URL` (and other env vars defined in `.env`) are available to the FastAPI/uvicorn process without requiring developers to export variables manually in every shell.
- Behavior is non-invasive: if `.env` is absent, startup still proceeds (and DB-dependent endpoints will fail with the existing clear runtime error if `DATABASE_URL` truly is not set).

No secrets were printed or committed; `.env` remains untracked/local as before.

## 6) Post-fix verification (local)

After restarting uvicorn with the updated `main.py`, the following endpoints returned **HTTP 200**:

- `GET /api/v1/forecast/health`
- `GET /api/v1/forecast/latest`
- `GET /api/v1/forecast/model`
- `GET /api/v1/analytics/energy/availability`
- `GET /api/v1/analytics/energy/monthly`
- `GET /api/v1/analytics/energy/yearly`

### Example verified payload highlights

- **forecast/latest** (example): `forecast_date` 2026-12-11, `forecast_origin_date` 2026-12-10, `predicted_energy_consumption_mu` ~254.38 (MU), model Lasso pipeline, note indicates data up to 2026-12-10 with required lags/rolling windows checked (no imputation). Response shape matches existing API contract.
- **analytics/availability**: `first_available_date` 2020-01-01, `last_available_date` 2026-12-10, counts consistent with prior Phase 9.1/9.3 expectations, `missing_calendar_dates_in_range` includes `["2022-02-14","2022-07-23"]` (as previously documented).
- **analytics/monthly**: returns month rows with `observed_days`/`expected_days`/`coverage_percentage`/`is_complete`; Feb/Jul 2022 show partial coverage consistent with known missing dates; note states sums of available daily observations only, no imputation.

### Service-layer sanity checks (with `.env` loaded)

Direct service calls succeeded in-repo (same `PYTHONPATH=src`, repo root):
- `ForecastService().forecast_latest()` returns a valid result.
- `AnalyticsService().get_availability()` / `get_monthly(None,None)` / `get_yearly(None,None)` return expected structures.

## 7) Files touched in this investigation

- **Modified:** `src/poweriq/api/main.py` (added `.env` loading at startup)
- **Added (this doc):** `research/PHASE_10_2_LIVE_API_FAILURE_INVESTIGATION.md`

No changes to:
- `src/poweriq/api/routes/*`, `src/poweriq/api/services/*`, `src/poweriq/storage/models.py`, forecasting pipeline code, model artifacts under `models/forecasting/`, or frontend source (beyond verification commands run separately).

## 8) Validation commands (recorded)

From repository root:

- Backend unit tests: `PYTHONPATH=src .venv/bin/python -m pytest -v` (see final run in this phase)
- Frontend: `cd frontend && npm test && npm run build`
- Repo hygiene: `git diff --check`

## 9) Notes / follow-ups (non-blocking)

- Consider documenting in README/runbook that the API loads `.env` from repo root when started via `poweriq.api.main:app` (now true). Alternative approaches (e.g. uvicorn `--env-file .env`, or loading in `db.py`) were not required; the chosen fix is minimal and localized.
- If the server is started from a different working directory in some deployments, `.env` discovery by this path resolution still points to `.../repo_root/.env` based on `main.py` location; verify in those deployment contexts if ever used.

## 10) Status

Investigation complete. Root cause identified and fixed; previously failing DB-backed endpoints verified returning 200 with expected payload semantics in the local environment.
