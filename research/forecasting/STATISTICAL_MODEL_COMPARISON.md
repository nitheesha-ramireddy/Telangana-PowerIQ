# Statistical Model Comparison (Phase 6, in progress)

**Status:** Incomplete full rolling-origin results. This document records the comparison framework and smoke-test observations only; **no final model selection** is made from the 2-day validation smoke.

## 1. Baselines (Phase 5, reference)
From `reports/forecasting/baseline_forecasting_results.json` (reproducible via existing code):
- Validation (2024-01-01–2025-12-31, common intersection context in Phase 5): naive MAE **7.33 MU** (strongest among baselines). See `research/forecasting/BASELINE_PERFORMANCE_COMPARISON.md`.
- Test naive MAE **7.87 MU** (Phase 5 report).

## 2. Comparison policy (intended)
- Compare SARIMAX/ETS configurations to **naive** on **identical common evaluation dates** per split (and report full eligible-date results separately).
- Select models using **validation only**; evaluate selected models on **test** only after selection (test not used for tuning).
- Prefer **MAE** as primary metric, with RMSE/WAPE secondary.

## 3. Smoke run (validation, 2 target dates only)
From `reports/forecasting/statistical/phase6_results.json` (run with `--max-val-days 2`):

| Model (config) | n_target | n_eligible | MAE (MU, smoke slice) |
|----------------|---------:|-----------:|----------------------:|
| ARIMA(1,1,1) | 2 | 2 | ~3.90 |
| ARIMA(2,1,1) | 2 | 2 | ~4.12 |
| ARIMA(1,1,2) | 2 | 2 | ~4.00 |
| SARIMA(1,1,1)(1,0,0,7) | 2 | 2 | ~3.83 |

**Caveat:** n=2 is far too small for any conclusion. These numbers are not comparable to Phase 5 validation aggregates in a meaningful way except as a pipeline sanity check.

## 4. ETS (smoke)
ETS runs were executed in the same smoke invocation across splits per the runner output files present; detailed aggregate metrics for the full intended windows are **not** summarized here because full-window runs were not completed. Constrained-segment behavior means eligibility can be low around gaps/history limits (see `PHASE_6_STATISTICAL_FORECASTING.md`).

## 5. Recommendation (current)
**No statistical model is recommended as superior to naive yet.** Full rolling-origin validation/test results are required. Until then, **retain naive as the operational benchmark** per Phase 5 guidance.