"""Monthly forecast service: seasonal-naive (lag 12) over complete monthly energy_met totals."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from poweriq.forecasting.monthly_data import build_monthly_aggregates
from poweriq.forecasting.monthly_models import forecast_seasonal_naive_12
from poweriq.storage.db import SessionLocal, get_engine

TZ_ASIA_KOLKATA = ZoneInfo("Asia/Kolkata")


class MonthlyForecastService:
    def forecast_next_month(self) -> dict[str, Any]:
        engine = get_engine()
        session = SessionLocal(bind=engine)
        try:
            aggs = build_monthly_aggregates(session)
        finally:
            session.close()
        # build history of complete months
        hist: dict[tuple[int, int], float] = {}
        complete_months = []
        for a in aggs:
            if a.is_complete and a.total_energy_met_mu is not None:
                hist[(a.year, a.month)] = float(a.total_energy_met_mu)
                complete_months.append((a.year, a.month))
        if not complete_months:
            raise ValueError("No complete monthly observations available")
        latest_complete = max(complete_months)  # (y,m)
        # forecast next month after latest complete? Or forecast the "upcoming" month
        # Common: forecast next calendar month = latest_complete + 1
        ly, lm = latest_complete
        if lm == 12:
            target_y, target_m = ly + 1, 1
        else:
            target_y, target_m = ly, lm + 1
        # Try seasonal naive
        try:
            fr = forecast_seasonal_naive_12(hist, target_y, target_m)
        except ValueError as e:
            raise ValueError(f"Cannot produce monthly forecast for {target_y:04d}-{target_m:02d}: {e}") from e
        # find info about target month in aggs (may be incomplete/partial)
        target_agg = None
        for a in aggs:
            if a.year == target_y and a.month == target_m:
                target_agg = a
                break
        generated_at = datetime.now(TZ_ASIA_KOLKATA).isoformat()
        return {
            "forecast_month": f"{target_y:04d}-{target_m:02d}",
            "forecast_year": target_y,
            "forecast_month_num": target_m,
            "forecast_origin_date": f"{latest_complete[0]:04d}-{latest_complete[1]:02d}-01",  # first day context
            "latest_complete_historical_month": f"{latest_complete[0]:04d}-{latest_complete[1]:02d}",
            "latest_actual_daily_observation_date": aggs[-1].last_obs_date.isoformat() if aggs and aggs[-1].last_obs_date else None,
            "predicted_monthly_energy_consumption_mu": fr.predicted_total_mu,
            "unit": "MU",
            "model_name": "Seasonal Naive (lag 12)",
            "model_configuration": "Predicted as the complete monthly total of the same calendar month in the previous year (from complete months only).",
            "forecast_horizon": "1 calendar month ahead (next month after latest complete historical month)",
            "forecast_generated_at_ist": generated_at,
            "data_coverage_note": (
                f"Based on complete monthly totals only. Latest complete month: {latest_complete[0]:04d}-{latest_complete[1]:02d}. "
                "Incomplete months are excluded from training/selection logic described here."
            ),
            "partial_current_month_info": (
                {
                    "month": f"{target_agg.year:04d}-{target_agg.month:02d}",
                    "observed_days": target_agg.observed_days,
                    "expected_days": target_agg.expected_days,
                    "is_complete": target_agg.is_complete,
                    "note": "Current/target month has partial observed days; this forecast is NOT a sum of daily forecasts for the rest of the month in this model.",
                }
                if target_agg
                else {"note": "No daily observations loaded for the forecast month yet."}
            ),
            "limitations": [
                "Only ~7 years of monthly history available; limited ability to learn complex seasonality/trends robustly.",
                "Seasonal naive assumes similar total to same month last year.",
                "This is a research prototype, not an operational guarantee.",
            ],
        }
