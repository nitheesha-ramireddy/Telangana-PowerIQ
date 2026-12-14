"""FastAPI app for Telangana PowerIQ (forecasting API)."""

from __future__ import annotations

from fastapi import FastAPI

from poweriq.api.routes.analytics import router as analytics_router
from poweriq.api.routes.forecast import router as forecast_router


def create_app() -> FastAPI:
    app = FastAPI(title="Telangana PowerIQ Forecast API", version="0.1.0")
    app.include_router(forecast_router)
    app.include_router(analytics_router)
    return app


app = create_app()
