"""Analytics API routes (v1) for historical energy_met data."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, HTTPException, Query

from poweriq.api.services.analytics_service import AnalyticsService


router = APIRouter(prefix="/api/v1/analytics/energy", tags=["analytics"])
_service = AnalyticsService()


@router.get("/daily")
def daily(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
):
    try:
        return _service.get_daily(start_date, end_date)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error") from e


@router.get("/monthly")
def monthly(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
):
    try:
        return _service.get_monthly(start_date, end_date)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error") from e


@router.get("/yearly")
def yearly(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
):
    try:
        return _service.get_yearly(start_date, end_date)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error") from e


@router.get("/availability")
def availability():
    try:
        return _service.get_availability()
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error") from e
