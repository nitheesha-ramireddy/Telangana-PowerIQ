# Phase 4 — Forecasting Feasibility (Research Only)

**Date:** 2026-12-13  
**Repository:** `/home/nitheesha/Telangana-PowerIQ` (branch `feat/phase-3-2-historical-eda`)  
**Status:** Research and methodology design only. **No models trained, no predictions generated, no schema/API/frontend changes, no data imputed.**

## 1. Purpose and scope
This document evaluates whether daily forecasting is feasible for Telangana state-level TGSLDC electricity targets using the current PostgreSQL dataset, compares candidate targets, and recommends an evaluation/targeting path. It is grounded in repository artifacts and read-only database queries performed for this phase.

**Out of scope (explicit):** ML training/fitting, forecasts, prediction APIs, UI, weather–electricity correlation modeling, district/hourly electricity fabrication, schema/migration changes, filling missing dates/values.

## 2. Evidence base (source of truth)
- `research/DATA_DICTIONARY.md` (TGSLDC daily state-level fields, units MU/MW)
- `research/eda/HISTORICAL_ELECTRICITY_COVERAGE.md`, `research/eda/ELECTRICITY_DATA_PROFILE.md`, `research/eda/PHASE_3_2_ELECTRICITY_EDA.md`
- `research/RESEARCH_GAPS.md`, `research/PHASE_1_FEASIBILITY_REPORT.md`
- Development DB (`DATABASE_URL`) read-only audit (2026-12-13): `electricity_observations` totals and per-metric coverage summarized below.

## 3. Candidate targets evaluated
| Candidate | `metric_name` (DB) | Unit | Interpretation (from Data Dictionary) |
|---|---|---|---|
| Energy met | `energy_met` | MU | Daily energy met (state, TGSLDC PSP). Energy unit; not MW. |
| Energy required | `energy_required` | MU | Daily energy required (state). Energy unit. |
| Unrestricted peak demand | `demand_unrestricted_peak` | MW | Unrestricted peak demand (labeled on sheet as MW). Power/peak measure; not daily energy. |

**Important:** MU and MW are not interchangeable. Any comparative narrative must preserve this distinction.

## 4. Data coverage and quality (from DB audit, 2026-12-13)
- Global (any metric): **min 2020-01-01, max 2026-12-10, 2534 distinct observation dates** in `electricity_observations`.
- Year-wise distinct dates (all metrics present in that count context): 2020: 366, 2021: 365, 2022: 363, 2023: 365, 2024: 366, 2025: 365, 2026: 344 (through 2026-12-10).
- **Known calendar gaps with no rows for any metric:** **2022-02-14, 2022-07-23** (documented in historical coverage).
- **Metric-specific missing dates (exist in global distinct set for other metrics but absent for the target):**
  - `energy_required`: missing **2025-11-01, 2026-05-11, 2026-06-04** (also absent on the two global-gap dates above in practice for this metric set context).
  - `demand_unrestricted_peak`: missing **2025-11-01, 2026-05-11, 2026-06-04** (same three as `energy_required` in this audit).
  - `energy_met`: **no missing dates among the 2534 global distinct dates** (has a row for each). Still subject to same two fully-missing calendar days? No: global distinct includes dates where any metric exists; `energy_met` exists on all 2534 global distinct dates — so it covers those 2534 dates (the two dates with nothing stored are absent from global distinct).
- Duplicates (state-level key `data_source_id, observation_date, metric_name`, `district_id` NULL): **0** in audited query.
- Geography: all state-level, `district_id` NULL. No district-level targets exist.

### Descriptive snapshots (from DB audit, available rows)
| metric_name | unit | n | mean | median | stddev (pop) | min | max | zeros | negatives |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| energy_met | MU | 2534 | 222.1550 | 219.2035 | 46.9149 | 97.3490 | 341.0820 | 0 | 0 |
| energy_required | MU | 2531 | 222.0905 | 219.0440 | 47.1619 | 0.0000 | 341.0820 | 1 | 0 |
| demand_unrestricted_peak | MW | 2531 | 11617.1553 | 11432.0000 | 3888.0159 | 5599.0000 | 148586.0 | 0 | 0 |

**Data quality flags (must be considered before modeling):**
- `energy_required` has **min 0.0 and 1 zero value** in the audited set — may indicate reporting anomaly or special case; requires source/ingest-report investigation before treating as normal demand proxy.
- `demand_unrestricted_peak` has **max 148586.0 MW** which is **implausible** for Telangana context compared to typical values in this series (median ~11.4k MW); this is a strong outlier/anomaly risk that must be investigated (source file/parse/report) before any modeling. Using it raw would likely distort baselines and error metrics.
- `energy_met` shows **no zeros/negatives** in this audit and has the most complete coverage over observed global dates (2534/2534). This is a data-coverage advantage but **does not** imply it is the only valid forecasting objective.

## 5. Time-series characteristics (observed, qualitative + measurable notes)
- **Granularity:** daily calendar dates (one record per date per metric when present). No intraday series in current dataset.
- **Trend/seasonality:** prior EDA (`PHASE_3_2_ELECTRICITY_EDA.md`, figures under `reports/eda/figures/`) indicates multi-year variation and seasonal/monthly patterns in energy metrics; formal decomposition not repeated here — any modeling must validate assumptions on the actual series (including gaps).
- **Missing observations:** present both as fully missing calendar dates (2022 gaps) and as metric-specific gaps (three dates for `energy_required`/`demand_unrestricted_peak`). **Do not fill by interpolation/imputation for training targets without a documented, justified method and explicit labeling**; for research baselines, prefer methods that tolerate gaps or use only contiguous windows with stated rules.
- **Autocorrelation/lag structure:** daily energy series typically exhibit strong lag-1 and weekly/annual seasonality patterns in power systems literature, but **empirical ACF/PACF should be computed on the chosen modeling series after defining gap handling** — not asserted here as a substitute for analysis.
- **Weekly patterns:** plausible but not quantified in this document; data are daily totals/peaks, not sub-daily load shapes.
- **Anomalies/outliers:** the peak demand maximum (148586 MW) is a critical anomaly candidate; also any sudden step changes should be cross-checked against ingest/source reports before modeling.

## 6. Forecasting approach comparison (research, no implementation)
See `research/forecasting/FORECASTING_METHODS_REVIEW.md` for details. In summary (ordered by typical complexity/cost): naive and seasonal-naive baselines → moving average → exponential smoothing / Holt-Winters (with seasonality choices) → classical statistical (ARIMA/SARIMA, with care for missing data) → lightweight ML on lag/calendar/exogenous features (e.g. tree ensembles/GBMs) **only if** feature engineering and leakage controls are rigorous. For CPU-only, small daily datasets (~2.5k points), simple baselines and well-tuned classical/ML baselines are practical; deep learning is generally **not justified** at this scale/data type without strong evidence.

## 7. Evaluation design (leakage-safe, recommended)
See `research/forecasting/EVALUATION_METHODOLOGY.md`. Key points: chronological splits only; define gaps explicitly (exclude or use gap-aware methods); rolling-origin evaluation recommended for final comparison; primary/secondary metrics chosen per target (see comparison doc); MAPE/sMAPE treated cautiously when values near/at zero (`energy_required` has a zero).

## 8. Preliminary target recommendation (evidence-based)
**Recommended first forecasting target (conditional): `energy_met` (MU, daily state-level).** Rationale (from audited facts):
- **Best coverage among candidates:** 2534/2534 global distinct dates present (no metric-specific gaps) → simplest chronological series handling for initial baselines.
- **No zeros/negatives observed** in audit; distributions appear numerically well-behaved relative to the other candidates (pending outlier review is still required in general, but no extreme-like anomaly flagged here comparable to the peak demand spike noted).
- **Directly meaningful as daily energy met** (operationally relevant) compared to `energy_required` which showed a zero value requiring explanation and also has metric-specific gaps.

**Targets to defer (do not start modeling first):**
- `demand_unrestricted_peak` (MW): **critical anomaly risk** (max 148586 MW) must be investigated and likely corrected/excluded rules defined before any credible modeling; also has metric-specific gaps and is a different physical quantity (peak) than daily energy — conflation risks exist.
- `energy_required` (MU): has a **zero value** and **metric-specific gaps** (three dates) plus conceptual overlap/definition questions vs `energy_met`; defer until data-quality questions resolved and compared against `energy_met` as a secondary objective if needed.

**Unresolved limitations (blockers for “production-grade” forecasting):**
- Source anomalies (notably peak demand max; energy_required zero) not yet traced to ingest/source reports in this phase.
- Metric-specific gaps for non-`energy_met` targets and global gaps (2022 dates) require explicit modeling policy.
- Only daily state-level TGSLDC + separate limited Hyderabad weather context exists historically in repo artifacts; **no district/hourly electricity targets** and **no verified statewide weather series** for exogenous features in this dataset — any weather-augmented modeling is out of scope until data/alignment is designed separately.
- Short effective history in some senses? 2019+ not present (starts 2020); ~6.9 years of daily points is modest but may allow simple baselines and careful ML experiments if gaps handled; still insufficient for strong long-horizon seasonal claims without validation.

**Minimum additional work before serious modeling:**
1. Investigate anomalies (peak max, energy_required zero, the three metric-specific gap dates) via raw ingest/source reports and parsed files.
2. Formalize a gap-handling policy per target (drop short gaps? restrict to contiguous segments for some models? document impacts).
3. Define a locked evaluation protocol (splits, metrics) on `energy_met` first (see `EVALUATION_METHODOLOGY.md`).
4. Establish naive/seasonal-naive/moving-average baselines on `energy_met` before any ML.

## 9. References
See `research/forecasting/FORECASTING_RESEARCH_REFERENCES.md`.