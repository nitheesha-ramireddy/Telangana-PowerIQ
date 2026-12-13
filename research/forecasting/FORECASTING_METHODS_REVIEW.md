# Forecasting Methods Review (Research, No Implementation)

This review is for daily state-level TGSLDC targets (starting with `energy_met`, MU) under CPU-only constraints and ~2.5k daily observations with known gaps. **No models are trained here.**

## 1) Naive forecast
- **Idea:** Predict next value as the last observed value (or last in training window).
- **Data needs:** Minimal (univariate series).
- **Pros:** Strong baseline in some series; trivial to compute.
- **Cons:** Ignores trend/seasonality; poor for structured demand patterns.
- **Suitability:** **Required baseline** to beat.

## 2) Seasonal naive
- **Idea:** Predict next value as value from same seasonal lag (e.g. 7 days for weekly, 365 for yearly) when available.
- **Data needs:** Enough history for the chosen season length; gaps complicate alignment.
- **Pros:** Captures strong weekly/annual seasonality if present.
- **Cons:** Sensitive to gaps and regime changes; 365-day lag needs long, clean history.
- **Suitability:** **Recommended baseline** after checking weekly/yearly patterns carefully (with gap policy).

## 3) Moving average (rolling mean)
- **Idea:** Smooth recent values (simple or weighted) as forecast.
- **Data needs:** Short window; gaps require defined handling (skip vs fill rules — avoid silent fabrication).
- **Pros:** Easy, reduces noise.
- **Cons:** Lags trends; weak for seasonality.
- **Suitability:** Optional simple baseline/contextual smoother, not a primary forecaster.

## 4) Exponential smoothing / Holt–Winters
- **Idea:** Weighted smoothing of level/trend/seasonality (ETS family).
- **Data needs:** Regular intervals preferred; classical implementations assume continuity — gaps must be handled (interpolation policies are dangerous; better to model on contiguous segments or use libraries that document behavior).
- **Pros:** Interpretable baselines for level+trend+seasonality.
- **Cons:** Assumptions can be violated; gap handling is non-trivial.
- **Suitability:** Reasonable next step **after** naive/seasonal-naive if series prepared carefully.

## 5) ARIMA / SARIMA
- **Idea:** Autoregressive integrated moving average with optional seasonal terms.
- **Data needs:** Stationarity considerations; seasonal terms need sufficient periods; **missing values require imputation or specialized methods** (many implementations do not natively handle arbitrary gaps well).
- **Pros:** Well-studied classical approach for univariate time series.
- **Cons:** Order selection complexity; gap handling risk; can be brittle on structural breaks.
- **Suitability:** Possible after establishing baselines and a **strict gap policy** (e.g. analyze contiguous blocks). Document all choices.

## 6) Lightweight ML with lag/calendar features (e.g. Random Forest, gradient boosting)
- **Idea:** Supervised regression using lag features, rolling stats, calendar encodings (dow/month), optionally exogenous variables if valid/aligned.
- **Data needs:** Enough samples; careful feature engineering; **no future leakage** in feature construction and splitting.
- **Pros:** Can capture nonlinearities; flexible with features.
- **Cons:** Needs disciplined validation (time-aware CV), feature leakage risks, can overfit small/dirty series; interpretability varies.
- **Suitability:** Reasonable after baselines if gap policy and leakage controls are rigorous. For CPU-only, tree-based methods are practical at this data scale.

## 7) Deep learning (LSTM/Transformers etc.)
- **Idea:** Sequence models learning temporal patterns.
- **Data needs:** Typically larger datasets; careful tuning.
- **Pros:** Powerful in some domains with abundant data.
- **Cons:** Higher complexity, compute, overfitting risk on ~2.5k daily points; harder to justify vs baselines.
- **Suitability:** **Not recommended** for this phase/project stage without strong evidence of need.

## Practical notes (this project)
- **Gaps:** any method assuming regular daily frequency requires an explicit policy (e.g. restrict to longest contiguous segment for a given experiment, or model with explicit time features — must be documented). Never silently fill targets.
- **Exogenous features:** weather is limited (Hyderabad sample historically) and spatially mismatched to state electricity; any future attempt needs separate design and is out of scope here.
- **Start simple:** establish naive and seasonal-naive baselines first; only then compare more complex methods.

## References (directional)
See `FORECASTING_RESEARCH_REFERENCES.md` for cited sources.