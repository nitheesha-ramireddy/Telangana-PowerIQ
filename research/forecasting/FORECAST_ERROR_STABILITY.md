# Forecast Error Stability (Phase 6.1)

## Data
Monthly MAE computed on common evaluation dates for naive, ARIMA(1,1,2), SARIMA(1,1,1)(1,0,0,7):
- `reports/forecasting/statistical/diagnostics/monthly_mae_validation.csv` (+ `.png`)
- `reports/forecasting/statistical/diagnostics/monthly_mae_test.csv` (+ `.png`)

## Observations (summary)
- **Validation:** SARIMA is often at or below naive MAE across most months in the produced table; ARIMA is mixed but generally closer to SARIMA than to naive in many months. Check the CSV for exact per-month values and month sample sizes (n per month varies).
- **Test (2026):** Monthly MAE shows variation by month; SARIMA typically competitive with or better than naive in several months, but not uniformly dominant in every month — inspect the chart/CSV for months with few observations.
- **Caution:** Months with small n are noisy; do not over-interpret single-month swings.

## Stability interpretation
- No strong evidence of SARIMA being worse than naive on average in either period; directionally favorable in aggregate.
- Performance is **not perfectly uniform** month-to-month (expected for real demand), but broad pattern supports SARIMA as the lower-error candidate among tested models in this dataset.
- A cumulative absolute-error view is recommended as a follow-up chart (not generated here) to visualize stability over time.

## Recommended next diagnostic (optional)
- Add cumulative sum of absolute errors over time for each model on common dates to visualize when gains accumulate.