# Phase 9 — Backend Forecasting API Integration

**Date:** 2026-12-14  
**Branch:** `feat/phase-3-2-historical-eda`  
**Status:** FastAPI endpoints added for Phase 8 finalized Lasso pipeline (local-only). No model retraining at startup.

## 1. Architecture (inspected)
- Existing project: Python package `poweriq` under `src/`, SQLAlchemy/Postgres via `poweriq.storage.db`, historical state-level `energy_met` loaded by `poweriq.forecasting.data.load_energy_met_state_series`.
- No prior FastAPI app; Phase 9 introduced a minimal app under `src/poweriq/api/`:
  - `api/main.py` (FastAPI app factory `create_app`, `app = create_app()`)
  - `api/routes/forecast.py` (versioned routes under `/api/v1/forecast`)
  - `api/services/forecast_service.py` (loads joblib pipeline + metadata, fetches DB data, builds prediction features, predicts)

## 2. Model loading
- Artifact: `models/forecasting/lasso_energy_met_pipeline.joblib`
- Metadata: `models/forecasting/lasso_energy_met_pipeline_metadata.json`
- Loaded lazily by `ForecastService` (cached after first load). No retraining at startup. Scaler is inside the saved Pipeline (fitted on train in Phase 8).

## 3. Feature generation flow (prediction)
- Loads all state-level `energy_met` observations via `load_energy_met_state_series` (DB session from `get_engine`/`SessionLocal`).
- Computes `target_date = max_obs_date + 1`, `forecast_origin_date = max_obs_date`.
- Uses `poweriq.forecasting.features.build_features_for_prediction(obs, target_date)` which enforces: exact lag calendar dates present, complete rolling windows present, **no imputation**, **no bridging gaps**. Raises `ValueError` with reasons if incomplete.
- Validates feature keys/order against metadata `feature_columns_in_order`; rejects if mismatch/missing.
- Predicts with the loaded Pipeline; rejects non-finite outputs.

## 4. Endpoints
- `GET /api/v1/forecast/health` — status, model load flag, model name, target metric/unit.
- `GET /api/v1/forecast/latest` — generates one-day-ahead forecast from latest eligible DB data. Returns `forecast_date`, `forecast_origin_date`, `predicted_energy_consumption_mu`, `unit` (MU), model info, horizon, data availability note.
- `GET /api/v1/forecast/model` — model family/algorithm/alpha/training range/feature count/horizon plus note pointing to research docs for historical eval metrics.

Errors: 503 if model artifact missing/unavailable; 422 for invalid/incomplete feature/data conditions; 500 for unexpected internal errors (messages are sanitized).

## 5. How to run locally
```bash
# from repo root, with DATABASE_URL set and DB populated
PYTHONPATH=src .venv/bin/uvicorn poweriq.api.main:app --reload
# docs: http://127.0.0.1:8000/docs
```

## 6. Testing
- Automated: `PYTHONPATH=src .venv/bin/python -m pytest -v` (includes API tests with mocks).
- Manual: call `/health`, `/model`, `/latest` against a running server with a valid DB and sufficient history (no gaps blocking required lags/rolling windows up to `max_obs_date+1`).

## 7. Limitations
- No authentication/authorization (local/dev focus).
- Forecast is only as reliable as data availability and the Phase 8 model assumptions; missing calendar dates cause hard rejection (by design).
- No historical backfill forecast endpoint exposed in this phase to avoid accidental use of future information.
- Database credentials must not be logged/exposed; errors return generic messages.
