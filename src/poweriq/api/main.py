"""FastAPI app for Telangana PowerIQ (forecasting API)."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from dotenv import load_dotenv

from poweriq.api.routes.analytics import router as analytics_router
from poweriq.api.routes.district_profile import router as district_profile_router
from poweriq.api.routes.forecast import router as forecast_router
from poweriq.api.routes.monthly_forecast import router as monthly_forecast_router

# Load .env from repository root (best-effort; no-op if missing)
_repo_root = Path(__file__).resolve().parents[3]
load_dotenv(_repo_root / ".env")


def create_app() -> FastAPI:
    app = FastAPI(title="Telangana PowerIQ Forecast API", version="0.1.0")
    app.include_router(forecast_router)
    app.include_router(analytics_router)
    app.include_router(monthly_forecast_router)
    app.include_router(district_profile_router)
    return app


app = create_app()
