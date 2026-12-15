"""Forecast API routes (v1)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from poweriq.api.services.forecast_service import ForecastService
from poweriq.api.services.refresh_service import run_tgsldc_refresh


router = APIRouter(prefix="/api/v1/forecast", tags=["forecast"])
_service = ForecastService()


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model_name: str | None
    target_metric: str
    target_unit: str


class LatestForecastResponse(BaseModel):
    latest_actual_observation_date: str
    forecast_origin_date: str
    forecast_date: str
    forecast_generated_at_ist: str
    predicted_energy_consumption_mu: float
    unit: str
    model_name: str
    model_version_or_config: str
    forecast_horizon: str
    data_availability_note: str
    data_freshness_status: str
    data_freshness_detail: str


class ModelInfoResponse(BaseModel):
    model_family: str
    algorithm: str
    selected_alpha: float | None
    target_metric: str
    target_unit: str
    training_date_range: dict
    feature_count: int
    forecast_horizon: str
    evaluation_metrics_note: str


@router.get("/health", response_model=HealthResponse)
def health():
    h = _service.health()
    if h.get("status") != "ok":
        # still return 200 with degraded status? Or 503. Better 200 with status field, but also note; user wants availability info.
        return h
    return h


@router.get("/latest", response_model=LatestForecastResponse)
def latest_forecast():
    try:
        res = _service.forecast_latest()
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail="Model artifact unavailable") from e
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)[:500]) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal forecast error") from e
    return LatestForecastResponse(
        latest_actual_observation_date=res.latest_actual_observation_date.isoformat(),
        forecast_origin_date=res.forecast_origin_date.isoformat(),
        forecast_date=res.forecast_date.isoformat(),
        forecast_generated_at_ist=res.forecast_generated_at_ist,
        predicted_energy_consumption_mu=res.predicted_value_mu,
        unit=res.unit,
        model_name=res.model_name,
        model_version_or_config=res.model_version_or_config,
        forecast_horizon=res.forecast_horizon,
        data_availability_note=res.data_availability_note,
        data_freshness_status=res.data_freshness_status,
        data_freshness_detail=res.data_freshness_detail,
    )


@router.get("/model", response_model=ModelInfoResponse)
def model_info():
    try:
        info = _service.model_info()
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail="Model artifact unavailable") from e
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal error") from e
    return ModelInfoResponse(
        model_family=info["model_family"],
        algorithm=info["algorithm"],
        selected_alpha=info.get("selected_alpha"),
        target_metric=info["target_metric"],
        target_unit=info["target_unit"],
        training_date_range=info.get("training_date_range", {}),
        feature_count=info.get("feature_count", 0),
        forecast_horizon=info.get("forecast_horizon", ""),
        evaluation_metrics_note=info.get("evaluation_metrics_note", ""),
    )


@router.post("/refresh")
def refresh_tgsldc_data(
    from_date: str | None = Query(default=None, description="YYYY-MM-DD (optional)"),
    to_date: str | None = Query(default=None, description="YYYY-MM-DD (optional, defaults to today IST)"),
    dry_run: bool = Query(default=False),
):
    """Trigger a safe, idempotent TGSLDC refresh. Never fabricates missing values."""
    try:
        return run_tgsldc_refresh(from_date=from_date, to_date=to_date, dry_run=dry_run)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Refresh failed: {type(e).__name__}: {e}") from e
