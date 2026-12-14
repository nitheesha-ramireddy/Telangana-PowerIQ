"""Monthly forecast API routes (v1)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from poweriq.api.services.monthly_forecast_service import MonthlyForecastService


router = APIRouter(prefix="/api/v1/forecast/monthly", tags=["forecast-monthly"])
_service = MonthlyForecastService()


class MonthlyForecastResponse(BaseModel):
    forecast_month: str
    forecast_year: int
    forecast_month_num: int
    forecast_origin_date: str
    latest_complete_historical_month: str
    latest_actual_daily_observation_date: str | None
    predicted_monthly_energy_consumption_mu: float
    unit: str
    model_name: str
    model_configuration: str
    forecast_horizon: str
    forecast_generated_at_ist: str
    data_coverage_note: str
    partial_current_month_info: dict
    limitations: list[str]


@router.get("", response_model=MonthlyForecastResponse)
@router.get("/", response_model=MonthlyForecastResponse)
def monthly_forecast():
    try:
        return _service.forecast_next_month()
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)[:500]) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal monthly forecast error") from e
