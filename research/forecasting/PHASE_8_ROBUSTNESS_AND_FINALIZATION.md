# Phase 8 — Robustness, Statistical Validation, and Finalization

**Date:** 2026-12-14  
**Branch:** `feat/phase-3-2-historical-eda`  
**Status:** Robustness analyses and reproducible final Lasso pipeline added. No new model families; no test-based tuning changes.

## 1. Statistical comparison methodology (Lasso vs Naive, Lasso vs SARIMA)
- Loss differential: `d_t = |e_baseline,t| - |e_lasso,t|`, with `e = actual - predicted` (MU). **Positive favors Lasso**.
- Splits analyzed separately: validation 2024-01-01–2025-12-31, test 2026-01-01–2026-12-10 (subject to available common predictions).
- Alignment: exact common dates across ML Lasso predictions (Phase 7.2) and naive/SARIMA eligible forecast files.
- **Moving Block Bootstrap (MBB):** non-circular MBB, block lengths {7,14,21}, B=5000, seed 42, percentile 95% CI for mean(d_t).
- **HAC/Newey–West DM-style test (absolute loss):** `g_t = |e_baseline,t|-|e_lasso,t|`, H0: E[g_t]=0. NW lag rule `floor(4*(n/100)^(2/9))` (validation lag 6, test lag 5 in reported runs), normal approximation p-value. Caution: HAC/DM assumptions and short test window limit certainty.

Outputs: `reports/forecasting/ml/robustness/lasso_vs_naive_mbb.csv`, `lasso_vs_sarima_mbb.csv`, `lasso_vs_naive_hac_dm.csv`, `lasso_vs_sarima_hac_dm.csv`, `robustness_summary.json`.

## 2. Validation and test inference results (summary)
From robustness outputs:
- **Lasso vs Naive (validation, n=731):** mean d=+1.359; MBB 95% CIs all exclude 0 (bl7 [1.090,1.629], bl14 [1.069,1.643], bl21 [1.071,1.653]); HAC-DM DM large, p≈0 (favors Lasso).
- **Lasso vs Naive (test, n=344):** mean d=+1.126; MBB CIs exclude 0 across bl7/14/21; HAC-DM p≈2.5e-6 (favors Lasso).
- **Lasso vs SARIMA (validation, n=731):** mean d=+0.890; MBB CIs exclude 0; HAC-DM p≈0.
- **Lasso vs SARIMA (test, n=344):** mean d=+0.880; MBB CIs exclude 0 across tested block lengths; HAC-DM p≈2.1e-6.

**Interpretation (careful):** On these aligned sets, dependence-aware MBB and HAC-DM indicate Lasso outperforms naive and SARIMA in both periods by absolute-error loss differentials; this strengthens the descriptive Phase 7.4 findings. Results do **not** imply universal superiority beyond this dataset/splits.

## 3. Temporal stability findings
Artifacts: `reports/forecasting/ml/robustness/monthly_performance.csv`, `quarterly_performance.csv`, `temporal_stability.png`, `best_model_counts_by_split.csv`, `temporal_detail_rows.csv`.

- Lasso generally achieves lower monthly MAE than naive and SARIMA in most months in the analyzed windows (see monthly CSV/plot), with positive mean paired differentials in favor of Lasso in aggregate periods.
- “Best by AE on a day” counts are recorded in `best_model_counts_by_split.csv`; Lasso is frequently best but not uniformly every period—some months show narrower margins.
- Large-error periods exist (see Phase 7.4 `worst_forecast_errors.csv` context); no interpolation/filling was performed.

## 4. Lasso alpha sensitivity
Artifact: `reports/forecasting/ml/robustness/lasso_alpha_sensitivity.csv`, `lasso_alpha_sensitivity.png` (grid `[0.0001,0.0005,0.001,0.005,0.01,0.05,0.1,1.0,10.0]`, scaler fit on train only, selection by validation MAE).

- Validation-best alpha remained **0.001** (MAE ~5.970 MU), consistent with Phase 7.2. Nearby small alphas performed similarly in trend; very large alphas degraded performance sharply. This suggests the chosen alpha is a reasonable local optimum under this protocol (not a guarantee of global optimality).

## 5. Final pipeline architecture (reproducible)
- Feature engineering: `src/poweriq/forecasting/features.py` (leakage-safe, calendar-aware; no imputation). ML dataset builder: `scripts/build_forecasting_features.py`.
- Final model: scikit-learn `Pipeline(StandardScaler(), Lasso(alpha=0.001, random_state=42, max_iter=20000))`, trained on train split (2020-01-01–2023-12-31) using `FEATURE_COLS_DEFAULT` order.
- Training script: `scripts/train_final_lasso_pipeline.py` → saves:
  - `models/forecasting/lasso_energy_met_pipeline.joblib`
  - `models/forecasting/lasso_energy_met_pipeline_metadata.json`
- Prediction helper example: `scripts/predict_with_final_lasso.py` (rejects missing/invalid required features; no silent imputation).
- One-day-ahead use: caller must supply features computed only from information available at forecast origin `t-1` following Phase 7.1 rules.

## 6. Reproducibility instructions
```bash
# (optional) rebuild ML feature dataset if DB/data available and desired
PYTHONPATH=src .venv/bin/python scripts/build_forecasting_features.py

# train/save final pipeline
PYTHONPATH=src .venv/bin/python scripts/train_final_lasso_pipeline.py

# run robustness + sensitivity (as done in Phase 8)
PYTHONPATH=src .venv/bin/python scripts/run_phase8_robustness.py
PYTHONPATH=src .venv/bin/python scripts/phase8_temporal_stability.py
PYTHONPATH=src .venv/bin/python scripts/phase8_lasso_sensitivity.py

PYTHONPATH=src .venv/bin/python -m pytest -v
git diff --check
```

## 7. Model artifact details and storage decision
- `models/forecasting/lasso_energy_met_pipeline.joblib`: ~1.9 KB (tiny). `lasso_energy_met_pipeline_metadata.json`: ~1.2 KB. **Decision:** commit these small artifacts to Git for reproducibility and to avoid requiring a training run for inference demos; regeneration is also documented via `scripts/train_final_lasso_pipeline.py`. If artifacts grow large later, switch to “regenerate-only” and document commands instead.

## 8. Remaining limitations
- Single region/metric, no exogenous variables, short test window, strict missing-date eligibility (no imputation). Robust tests use normal approximation for DM and non-circular MBB; assumptions should be kept in mind. Operational deployment (API/UI, monitoring, retraining schedule) is out of scope.

## 9. Final model-selection recommendation (research)
- **Current recommended research candidate:** Lasso (α=0.001) with the Phase 7.1 feature set and the saved pipeline, pending continued out-of-sample monitoring. Prefer it over naive and SARIMA(1,1,1)(1,0,0,7) based on observed MAE/WAPE and strengthened by Phase 8 paired robustness checks on available aligned sets. Do **not** claim universal superiority; revisit if data distribution, geography, or horizons change.
