# Statistical Model Comparison (Phase 6 — Validation)

## Baseline (Phase 5 reference / recomputed)
Validation window 2024-01-01–2025-12-31 (n_eligible 731 for these methods in validation runs): **naive MAE 7.33 MU** is the key benchmark.

## Validation results (full, this run)
From `reports/forecasting/statistical/phase6_results.json` (validation-only):

| Method/config | n_eligible | MAE (MU) | RMSE (MU) | WAPE (%) | Fit fails | Elapsed (s) |
|---|---:|---:|---:|---:|---:|---:|
| naive (baseline) | 731 | 7.3297 | (see JSON) | (see JSON) | n/a | n/a |
| ARIMA(1,1,1) | 731 | 7.0257 | ~10.919 | ~3.197 | 0 | ~169 |
| ARIMA(2,1,1) | 731 | 7.0333 | ~10.998 | ~3.200 | 0 | ~295 |
| ARIMA(1,1,2) | 731 | 7.0129 | ~10.898 | ~3.191 | 0 | ~379 |
| SARIMA(1,1,1)(1,0,0,7) | 731 | **6.8600** | ~10.722 | ~3.121 | 0 | ~305 |
| ETS(A,N,N) | 731 | 7.3297 | ~11.401 | ~3.336 | 0 | ~6 |
| ETS(A,A,N) | 731 | 7.3209 | ~11.378 | ~3.332 | 0 | ~50 |
| ETS(A,Ad,N) | 731 | 7.3299 | ~11.405 | ~3.336 | 0 | ~59 |

(Exact RMSE/WAPE/MAPE/sMAPE values are in the JSON.)

## Common-date comparison
All listed models/baseline above were evaluated on the same validation target dates with n_eligible 731 in this run (common set effectively the full validation attempted set for these methods). Therefore the table above is a **common-date-style comparison** for this validation window.

## Interpretation (validation only)
- **SARIMAX configs** improved MAE over naive by roughly **~0.30–0.47 MU** on validation (best: SARIMA(1,1,1)(1,0,0,7), MAE 6.86 vs 7.33). No fit failures recorded.
- **ETS (constrained)** stayed very close to naive (tiny differences), suggesting limited benefit from these simple ETS forms under the segment policy on this series/window.
- **Test set was not run.** Any selection should be provisional until test evaluation is performed.

## Recommendation (provisional, validation-only)
If proceeding to a **test evaluation step** (separately approved), prioritize evaluating **SARIMA(1,1,1)(1,0,0,7)** (best validation MAE among tested) and optionally the best non-seasonal ARIMA (`ARIMA(1,1,2)`) as a simpler comparator on the **reserved 2026 test set** using the same leakage-safe rules. **Do not use test results to change these choices after the fact.** If test does not confirm improvement, retain **naive** as benchmark.