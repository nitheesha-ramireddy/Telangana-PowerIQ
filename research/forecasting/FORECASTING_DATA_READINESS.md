# Forecasting Data Readiness (Phase 4.1)

## Purpose
This document states **forecasting readiness** for TGSLDC daily state-level electricity candidates after Phase 4.1 anomaly/gap investigation. It is **decision-support only** (no model training, no data changes).

**Sources of truth for this assessment:** `research/forecasting/DATA_ANOMALY_INVESTIGATION.md`, `research/forecasting/FORECAST_TARGET_COMPARISON.md`, `research/forecasting/PHASE_4_FORECASTING_FEASIBILITY.md`, `research/eda/HISTORICAL_ELECTRICITY_COVERAGE.md`, `research/eda/ELECTRICITY_DATA_PROFILE.md`, and inspected raw reports/code paths referenced therein.

**Hard rules (reminder):** Do **not** insert/replace/fill missing values or missing dates (including `2022-02-14`, `2022-07-23`) for any future forecasting work without explicit separate approval and documented provenance. Do **not** begin model training/forecast implementation without separate approval.

---

## Global calendar/context (all candidates)
- **Geography/unit scope (current repo):** daily, state-level TGSLDC (`tgslcc_psp`), units as in DB (`MU` for energy metrics, `MW` for peak/deficit fields).
- **Observed coverage context (from repo EDA):** long daily history through late 2026 in covered ranges; **globally missing calendar dates** documented: **2022-02-14**, **2022-07-23** (no electricity rows for any metric). These are **SOURCE_REPORTING_GAP**-class absences in current evidence (see investigation report).
- **No district/hourly electricity targets** and **no verified statewide weather exogenous series** integrated in-repo for forecasting features (per Phase 4).

---

## Candidate readiness summary

### 1) `energy_met` (MU) — **Recommended first candidate (conditional)**
**Readiness:** **Usable for an initial baseline study with documented caveats** (best coverage among the three).

**Evidence (high level):**
- Present on all globally covered distinct dates in repo summaries (**2534/2534** distinct dates context per Phase 4 comparison). **Metric-specific gaps** called out for other targets (2025-11-01, 2026-05-11, 2026-06-04) **do not remove `energy_met`** on those dates (those dates have `energy_met` present).
- No negative values reported in prior audits; basic sanity acceptable for a baseline framing.
- Anomalies comparable to the peak/zero cases investigated do **not** implicate `energy_met` in the same way (the flagged issues are on other metrics/dates as documented).

**Remaining risks / caveats:**
- Global missing dates **2022-02-14, 2022-07-23** remain gaps (do not fabricate).
- Downstream joins to other datasets require their own gap/alignment policies.
- Evaluation protocol must be chronological (no shuffling) when modeling is approved later.

**Recommended handling for gaps/missing dates:**
- Treat gaps as **missing observations** in the series index; do **not** impute silently. Document any window exclusions.
- If using libraries/models that require contiguous daily indices, prefer an explicit `NaN`/missing mask strategy approved for the experiment, or restrict to contiguous segments with justification — **no values invented**.

---

### 2) `energy_required` (MU) — **Not ready for baseline forecasting without handling rules**
**Readiness:** **Conditional / hold for now** until zero-value semantics and field-level gaps are addressed in study design.

**Evidence (high level):**
- Investigated **2025-10-04 = 0.0 MU** is **CONFIRMED_SOURCE_VALUE** vs inspected source XLSX (matches DB). Operationally suspicious given same-day `energy_met` 233.51 MU context; treated as **SOURCE_ANOMALY risk** (meaning unclear). Validation does not treat `0.0` as invalid for this field.
- **Metric-specific SOURCE_REPORTING_GAPs (source cells None):** **2025-11-01**, **2026-05-11**, **2026-06-04** have **no `energy_required` rows** in DB (only `energy_met` present on those dates). DB absence is consistent with parser/ingest skipping None (no defect evidenced).
- Global missing dates **2022-02-14, 2022-07-23** also affect completeness expectations.

**Remaining risks / caveats:**
- Any zero in evaluation/training windows can distort percentage errors (e.g. MAPE undefined/unstable); if `energy_required` is used, prefer **MAE/RMSE/WAPE** with explicit rules and document the 2025-10-04 handling.
- Gaps require an explicit policy (exclude dates, segment series, or avoid the target) — **no imputation**.

**Recommended handling for gaps/missing dates and the known zero:**
- **2025-10-04 (0.0):** do **not** drop silently without recording; options (choose one per approved experiment, documented): exclude that date from metric computation for this target, or treat as suspect and exclude, or proceed only with a note — **no replacement value**.
- **2025-11-01, 2026-05-11, 2026-06-04:** no `energy_required` observation exists (source gap). Treat as **missing**; do **not** fill from `energy_met` or other columns.
- **2022-02-14, 2022-07-23:** global missing — treat as **missing**.
- Prefer deferring this target until a clear modeling question and approved cleaning policy exist.

---

### 3) `demand_unrestricted_peak` (MW) — **Not ready; high anomaly risk**
**Readiness:** **Not ready for forecasting baselines** until outliers/anomalies are resolved under an approved policy.

**Evidence (high level):**
- Investigated extreme: **2024-09-18 = 148586.0 MW** is **CONFIRMED_SOURCE_VALUE** vs inspected source XLSX and matches DB; flagged as **SOURCE_ANOMALY** (implausible vs typical scale, e.g. ~11.4k MW median context). Root cause in source reporting **UNRESOLVED**.
- **Metric-specific SOURCE_REPORTING_GAPs:** same field-absence pattern as `energy_required` on **2025-11-01, 2026-05-11, 2026-06-04** (no peak rows in DB because source cells None).
- Global missing dates **2022-02-14, 2022-07-23** apply.

**Remaining risks / caveats:**
- Outliers can dominate RMSE and destabilize baselines; percentage metrics are unreliable.
- This is a **power/peak** series (MW), not daily energy (MU) — different decision use-case than energy met/required forecasting.

**Recommended handling for gaps/missing dates and known anomaly:**
- **2024-09-18:** treat as **untrusted/anomalous** until source clarification. Do **not** correct values. Allowed approaches only if separately approved and documented: exclude the date, or apply a documented robust rule (e.g. censor/winsorization note) — **no silent overwrite**.
- **2025-11-01, 2026-05-11, 2026-06-04:** missing peak observations (source gap) — do **not** impute.
- **2022-02-14, 2022-07-23:** global missing — do **not** impute.
- If used, emphasize **MAE/RMSE** with outlier documentation and consider separate peak-event analysis rather than naive global baselines.

---

## Cross-cutting guidance (apply to any future approved forecasting work)
1. **No fabrication:** Never insert, interpolate, or “fill” missing dates/values in DB or in analysis outputs presented as observed data. Document gaps explicitly.
2. **Chronological evaluation only:** Train/validation/test splits must be time-ordered; no random shuffling of the time series.
3. **Provenance:** Keep `raw_source_ref`, ingest run/report references, and this investigation report linked in experiment notes.
4. **Metric choice:** For targets with zeros or heavy tails/anomalies, prefer **MAE/RMSE/WAPE** over MAPE/sMAPE and state limitations.
5. **Approval gate:** Model training, hyperparameter tuning at scale, or any operational forecast pipeline requires **separate explicit approval** after this readiness review is acknowledged.

## Suggested next steps (non-binding, investigation outcomes)
- Proceed with a **small, documented baseline experiment only on `energy_met` (MU)** if/when approved, using a locked date range and explicit handling of global gaps (exclude or segment) with no imputation.
- Revisit `energy_required` only after defining treatment of **0.0 on 2025-10-04** and field gaps, plus metric policy.
- Revisit `demand_unrestricted_peak` only after resolving or formally policy-handling the **2024-09-18** anomaly and documenting peak-specific evaluation goals.

## References
- `research/forecasting/DATA_ANOMALY_INVESTIGATION.md`
- `research/forecasting/FORECAST_TARGET_COMPARISON.md`
- `research/forecasting/PHASE_4_FORECASTING_FEASIBILITY.md`
- `research/eda/HISTORICAL_ELECTRICITY_COVERAGE.md`
- `research/eda/ELECTRICITY_DATA_PROFILE.md`