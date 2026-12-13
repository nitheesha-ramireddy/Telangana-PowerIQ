# Evaluation Methodology (Leakage-Safe, Proposed)

## Principles
- **Time order only:** all training data must precede validation/test data in time.
- **No target imputation:** do not fabricate missing `y` values. Define a policy per experiment (e.g. evaluate only on dates with observed targets; for gap-aware models document behavior).
- **No feature leakage:** any lag/rolling features must use only information available at prediction time; scaling/encoding parameters fit on training folds only.
- **Reproducibility:** fixed date cutoffs or documented rolling-origin protocol; random seeds fixed where stochastic methods used.

## Recommended split strategy (initial, for `energy_met`)
Given verified coverage 2020-01-01–2026-12-10 with small gaps:
- **Chronological split (example, to be refined to actual available dates):**
  - **Train:** 2020-01-01 – 2023-12-31 (long history, includes multiple years)
  - **Validation:** 2024-01-01 – 2025-12-31 (recent years for tuning)
  - **Test:** 2026-01-01 – 2026-12-10 (most recent available window)
- Adjust boundaries to **exclude or separately report** effects of the known global gaps (2022-02-14, 2022-07-23 absent) and note they fall inside early periods (train) — their absence is part of data reality.
- Prefer **rolling-origin (expanding window)** evaluation for final model comparison once baselines are set: e.g. origin moves forward monthly/quarterly, forecast horizon fixed (start with **1-day ahead**).

## Forecast horizon
- **Primary:** **1-day ahead** (operationally natural for daily series; simplest evaluation).
- **Future extensions:** multi-day horizons (e.g. 7, 14 days) only after 1-day pipeline is validated; document error accumulation and calendar effects.

## Handling missing dates/values
- If a target date is missing in the series, it **cannot** be evaluated as a supervised point unless you explicitly redefine the task (not recommended). Default: **exclude missing target dates from error computation** and report the count of evaluated points per split.
- Do **not** interpolate target values. Exogenous joins (if any later) must use only past/available information aligned by date with clear rules.

## Metrics (definitions, intuition, caveats)
Let $y_t$ be actual, $\hat{y}_t$ forecast, $n$ evaluated points.

- **MAE** (Mean Absolute Error): $\frac{1}{n}\sum |y_t-\hat{y}_t|$. Same units as target (MU or MW). Robust to scale interpretation; easy to explain.
- **RMSE** (Root Mean Squared Error): $\sqrt{\frac{1}{n}\sum (y_t-\hat{y}_t)^2}$. Penalizes large errors more; same units.
- **MAPE** (Mean Absolute Percentage Error): $\frac{100\%}{n}\sum \left|\frac{y_t-\hat{y}_t}{y_t}\right|$ when $y_t \neq 0$. **Problematic** if $y_t$ can be zero or near zero (division issues, explosion). `energy_required` had a zero in history — MAPE is unreliable there.
- **sMAPE** (symmetric MAPE, common variant): $100\%\cdot\frac{1}{n}\sum \frac{|y_t-\hat{y}_t|}{(|y_t|+|\hat{y}_t|)/2}$ (formula variant dependent; document if used). Reduces some zero issues but still has edge cases and is not a true percentage error in all interpretations.
- **WAPE** (Weighted Absolute Percentage Error): $\frac{\sum |y_t-\hat{y}_t|}{\sum |y_t|}\cdot 100\%$ (when denominator > 0). Often preferred over MAPE for aggregated/error-on-totals views; more stable when individual $y_t$ near zero in some forms — still be cautious if denominator is zero.

### Recommendations by candidate (initial)
- **`energy_met` (MU), `energy_required` (MU):** **Primary:** MAE (interpretable in MU). **Secondary:** RMSE, WAPE. Use MAPE/sMAPE only with caution and explicit exclusion/reporting of near-zero cases; note `energy_required` had a historical zero.
- **`demand_unrestricted_peak` (MW):** **Primary:** MAE (MW). **Secondary:** RMSE (sensitive to outliers — investigate anomalies first). Percentage metrics are fragile given scale/outliers; avoid as primary until data cleaned.

## Reporting requirements
For every experiment report: split dates, number of evaluated points, count of excluded missing targets, metric values, and any data-cleaning rules applied (with justification). No hidden imputation.