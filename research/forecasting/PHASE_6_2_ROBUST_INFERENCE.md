# Phase 6.2 — Robust Inference (Implemented Results)

**Date:** 2026-12-14  
**Branch:** `feat/phase-3-2-historical-eda`  
**Status:** Implemented for OOS forecast errors: ACF/PACF plots generated; non-circular MBB and HAC-Newey–West DM tests run on validation and test (absolute loss). In-sample SARIMA residual ACF/PACF not generated in this pass.

## 1. Data and alignment
- Common dates per split from existing forecast CSVs (naive + ARIMA(1,1,2) + SARIMA(1,1,1)(1,0,0,7)), eligible only. Validation n_common=731, test n_common=344.
- Error: `e_t = actual_t - predicted_t` (MU). Loss differential: `d_t = |e_naive_t| - |e_model_t|` (positive favors model).

## 2. ACF/PACF (out-of-sample)
- Plots in `reports/forecasting/statistical/diagnostics/acf_pacf_{split}_{model}.png` for validation/test × naive, ARIMA(1,1,2), SARIMA(1,1,1)(1,0,0,7). Lags up to min(40, n/2−1), 95% bands (statsmodels). No imputation of missing dates (series aligned to existing eligible points).

## 3. Moving-block bootstrap (MBB), absolute loss d_t
- Method: non-circular moving block bootstrap, percentile 95% CI, B=5000, seed=42, block lengths tested {7,14,21} (skipped if >n).
- Outputs: `reports/forecasting/statistical/diagnostics/phase6_2_mbb_results.csv`, `phase6_2_robust_inference.json`.

**Validation (n=731):**
- ARIMA vs naive: bl7 mean +0.317 (CI [0.118, 0.519]); bl14 (+0.317, [0.120, 0.508]); bl21 (+0.317, [0.113, 0.504]). CIs exclude 0 across tested block lengths.
- SARIMA vs naive: bl7 (+0.470, [0.254, 0.680]); bl14 (+0.470, [0.257, 0.676]); bl21 (+0.470, [0.242, 0.666]). CIs exclude 0.
- SARIMA vs ARIMA: bl7 (+0.153, [−0.013, 0.313]); bl14 (+0.153, [−0.029, 0.301]); bl21 (+0.153, [−0.027, 0.296]). CIs include 0 for all tested block lengths (weak evidence of SARIMA advantage over ARIMA under dependence-aware CI).

**Test (n=344):**
- ARIMA vs naive: bl7/bl14/bl21 mean +0.127; CIs include 0 (e.g. bl21 [−0.177, 0.487]).
- SARIMA vs naive: mean +0.245 across block lengths; CIs include 0 in all tested cases (bl21 [−0.024, 0.542]) — borderline in lower bound depending on block length but still crosses 0.
- SARIMA vs ARIMA: mean +0.118; CIs include 0 (bl21 [−0.105, 0.304]).

## 4. HAC-Newey–West DM (absolute loss), normal approximation
- g_t = |e_naive,t|−|e_model,t|, H0: E[g_t]=0. NW lag by rule floor(4*(n/100)^(2/9)): validation lag 6, test lag 5. Outputs in `phase6_2_hac_dm_results.csv` and JSON.

**Validation:** ARIMA vs naive DM=3.23, p=0.00125 (reject H0 in favor of g>0). SARIMA vs naive DM=4.90, p≈9.6e-7. SARIMA vs ARIMA DM=2.22, p=0.0266.
**Test:** ARIMA vs naive DM=0.818, p=0.414. SARIMA vs naive DM=1.823, p=0.0683. SARIMA vs ARIMA DM=1.170, p=0.242.

## 5. Interpretation (honest)
- **Validation:** Dependence-aware evidence (MBB CIs, HAC-DM p-values) supports ARIMA and SARIMA outperforming naive on absolute error; SARIMA also shows some advantage over ARIMA by DM (p~0.027) though MBB CIs for SARIMA vs ARIMA cross 0 — mixed but leaning toward SARIMA.
- **Test (single year, n=344):** Point estimates favor SARIMA/ARIMA over naive, but MBB CIs for ARIMA/SARIMA vs naive cross 0 across tested block lengths and HAC-DM p-values are >0.05 (SARIMA vs naive borderline at p~0.068). Evidence is **not strong** under dependence-aware inference; results are suggestive but inconclusive for a firm “beats naive” claim on test alone.
- **Recommendation (provisional):** SARIMA(1,1,1)(1,0,0,7) remains the best-performing candidate in validation and shows favorable point estimates on test, but added statistical confidence on test is limited. Retain naive as a transparent baseline; prefer SARIMA only if the small expected MAE improvement is operationally worth complexity, acknowledging uncertainty.

## 6. Reproducibility
- Script: `scripts/run_phase62_robust_inference.py` (MBB + HAC-DM). ACF/PACF OOS plots generated separately (documented in prior commit). Outputs in `reports/forecasting/statistical/diagnostics/phase6_2_*`.
- Seeds: MBB seed 42, B=5000. Block lengths {7,14,21}. HAC lag rule as stated.
## Phase 6.3 addition
In-sample SARIMA(1,1,1)(1,0,0,7) residual ACF/PACF (train+validation, 2020-01-01–2025-12-31, test excluded) saved as `diagnostics/acf_pacf_insample_sarima.png` with diagnostics in `diagnostics/insample_sarima_residual_diagnostics.json`.
