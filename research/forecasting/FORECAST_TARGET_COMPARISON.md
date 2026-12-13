# Forecast Target Comparison (Phase 4)

## Candidates
1. **`energy_met` (MU)** — daily state-level TGSLDC energy met.
2. **`energy_required` (MU)** — daily state-level TGSLDC energy required.
3. **`demand_unrestricted_peak` (MW)** — daily state-level unrestricted peak demand (MW).

## Comparison matrix (evidence-based)
| Criterion | energy_met (MU) | energy_required (MU) | demand_unrestricted_peak (MW) |
|---|---|---|---|
| **Metric definition (repo)** | Energy met (daily, state). Data Dictionary: MU. | Energy required (daily, state). MU. | Unrestricted peak demand (daily, state). MW (not energy). |
| **Data coverage (distinct dates present)** | **2534 / 2534** global distinct dates (best). | 2531 / 2534 (missing 2025-11-01, 2026-05-11, 2026-06-04 plus aligned with global gaps in effect). | 2531 / 2534 (same three metric-specific gaps). |
| **Date range (rows)** | 2020-01-01–2026-12-10 | 2020-01-01–2026-12-10 | 2020-01-01–2026-12-10 |
| **Data quality flags** | No zeros/negatives in audit; anomalies not exhaustively scanned but no extreme like peak flag here. | **1 zero** (min 0.0) in audit; requires investigation. Metric-specific gaps. | **Extreme max 148586.0 MW** (implausible vs typical ~11.4k MW median) — **critical anomaly**; requires source investigation before modeling. |
| **Units / interpretability** | MU (energy). Directly tied to “energy met” reporting. | MU (energy). May relate to deficits; definition nuances matter. | MW (power/peak). Different objective than daily energy forecasting. |
| **Time-series suitability (daily)** | Strong candidate for daily level forecasting (continuous coverage over observed dates). | Usable in principle but gaps + zero need handling/justification. | Possible as daily peak series but anomaly risk and different decision use-case. |
| **Forecasting feasibility (current state)** | **Highest among the three** for an initial baseline study (coverage + clean basic stats). | Medium-low until zero/gaps explained. | **Low now** until anomalies resolved; also may need different evaluation focus (peaks). |
| **Evaluation reliability risks** | Lower gap-related risk for series construction; still need gap policy if any external joins later. | MAPE/sMAPE risky if zeros appear in evaluation windows (has at least one zero in history) — prefer WAPE/MAE/RMSE emphasis. | Outliers can dominate RMSE and distort baselines; MAPE undefined/unstable near odd scales — require robust metric discussion. |
| **Research value** | Good baseline for state daily energy met forecasting. | Useful comparative target if definitions clarified. | Useful for peak planning context but requires data cleaning discipline first. |

## Recommendation
- **Use first:** **`energy_met` (MU)** for the initial forecasting feasibility study and first baselines.
- **Defer:** `energy_required` (MU) until zero value and metric-specific gaps are investigated and a clear modeling question is stated; `demand_unrestricted_peak` (MW) until the 148586 MW anomaly (and any others) are traced to source/ingest reports and a cleaning policy is agreed.
- **Not recommended now:** treating any target as ready for production forecasting without anomaly/gap resolution and a locked chronological evaluation protocol.

## Unresolved data limitations (must stay visible)
- Metric-specific gaps for non-`energy_met` targets on 2025-11-01, 2026-05-11, 2026-06-04 (and global gaps 2022-02-14, 2022-07-23).
- No district/hourly electricity targets; no verified statewide weather exogenous series integrated in this repo for forecasting features.
- Source/report investigation pending for flagged anomalies (peak max, energy_required zero).