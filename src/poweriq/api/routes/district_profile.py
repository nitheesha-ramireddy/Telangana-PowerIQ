"""District profile API routes (v1) - connection distribution profiles only."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from poweriq.api.services.district_profile_service import DistrictProfileService

router = APIRouter(prefix="/api/v1/analytics/districts", tags=["district-analytics"])
_service = DistrictProfileService()


@router.get("/connection-profile")
def connection_profile(reporting_year: str = Query(default="2023-24")):
    try:
        return _service.get_connection_profile(reporting_year)
    except ValueError as e:
        # Unsupported year / user-facing validation errors
        raise HTTPException(status_code=422, detail=str(e)) from e
    except Exception as e:
        # Missing/invalid curated artifact or unexpected errors
        raise HTTPException(status_code=500, detail="Internal server error") from e
