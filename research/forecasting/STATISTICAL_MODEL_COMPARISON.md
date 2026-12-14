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
## Test results (2026-01-01–2026-12-10), common dates (n=344)
| Model | MAE (MU) | RMSE (MU) | WAPE (%) |
|---|---:|---:|---:|
| naive | 7.869 | 12.141 | 3.424 |
| ARIMA(1,1,2) | 7.742 | 10.757 | 2.811 |
| SARIMA(1,1,1)(1,0,0,7) | **7.624** | **10.726** | **2.768** |

**Validation vs test (MAE):** naive 7.330 → 7.869; ARIMA(1,1,2) 7.013 → 7.742; SARIMA(1,1,1)(1,0,0,7) 6.860 → 7.624. Errors increased on test relative to validation for all three (harder period), but the **relative ranking preserved**: SARIMA best, then ARIMA, then naive.

**Answers (test):** (1) SARIMA outperformed naive on common test dates (lower MAE/RMSE/WAPE). (2) ARIMA(1,1,2) outperformed naive (small margin). (3) SARIMA outperformed ARIMA. (4) Validation improvement direction generalized (all three better/worse in same order trend sense? ranking held; magnitudes worsened) — qualitative generalization of ranking held, absolute gains smaller in effect vs naive? No: naive also worsened. Ranking held. (5) Coverage full on evaluated set (n_eligible 344, no fit failures). (6) SARIMA gave modest additional improvement over ARIMA on test (~0.118 MU MAE) at higher fit cost (runtime) — modest justification depending on use case. (7) **Recommended benchmark going forward (provisional):** SARIMA(1,1,1)(1,0,0,7) is the best among tested on both validation and test common-date evaluations; however improvements over naive are modest (~0.25 MU MAE on test). If simplicity/operational cost matters more than this small gain, naive remains defensible. This is **not** a claim of universal superiority.

## Phase 6.1 additions
See `research/forecasting/PHASE_6_1_DIAGNOSTIC_ANALYSIS.md`, `research/forecasting/FORECAST_ERROR_STABILITY.md`, and `reports/forecasting/statistical/diagnostics/*` for error distributions, monthly stability, paired bootstrap results, and diagnostic JSON/plots.

## Phase 6.2 (robust inference)
See `research/forecasting/PHASE_6_2_ROBUST_INFERENCE.md` for planned/defined methods (ACF/PACF of OOS errors, moving-block bootstrap, HAC-aware DM) and caveats. Phase 6.1 used IID bootstrap; dependence-aware reanalysis is recommended before strong causal/statistical claims on the test period.

### Phase 6.2 robust inference (summary)
- MBB (non-circular, B=5000, bl∈{7,14,21}): validation CIs exclude 0 for ARIMA/SARIMA vs naive; SARIMA vs ARIMA CIs include 0. Test: all key comparisons have CIs crossing 0 (SARIMA vs naive borderline at some blocks). See `phase6_2_mbb_results.csv`.
- HAC-DM (NW, abs loss): validation p<0.05 for ARIMA/SARIMA vs naive and SARIMA vs ARIMA (mixed). Test: p=0.414 (ARIMA vs naive), p=0.068 (SARIMA vs naive), p=0.242 (SARIMA vs ARIMA) — not significant at 0.05.
