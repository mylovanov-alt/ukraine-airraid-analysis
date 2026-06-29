# Technical memo — specifications and statistical tests

**Project:** Ukraine air-raid alerts — danger, temporal structure, prediction, and a stockpile model of rear salvos.
**Authors:** Tymofiy Mylovanov and Claude (Anthropic).
**Scope:** this memo documents every metric, model specification, and statistical test used in the project, with the estimator, the null hypothesis, the test statistic, and the result. All inference is implemented in pure NumPy (`src/lib_stats.py`); no scipy / scikit-learn / statsmodels.

---

## 0. Data and the core metric

**Source.** Canonical `Vadimkin/ukrainian-air-raid-sirens-dataset`, `official_data_en.csv`: 274,967 official alert intervals, 2022-03-15 → 2026-06-28, 25 oblasts. Each row is `(oblast, raion, hromada, level, started_at, finished_at)`.

**Independent verification.** We re-collected the source Telegram channel @air_alert_ua via the user API (`src/collect_airalert.py`) and parsed it into the same interval schema (`src/analyze.py`). Over the overlap window: daily-count Pearson r = 0.9996; 98.7% of canonical alert starts matched an independently collected start within ±60 s (median nearest-neighbour delta 0 s); volume ratio 0.988. `src/manual_check.py` emits per-day HTML aligning each Telegram permalink to its dataset row. Conclusion: the dataset faithfully reproduces the source.

**Reporting-regime break.** Alerts are issued at **oblast** level before ≈Dec 2025 and at **raion** level after (raion-level alerts/quarter: ~0 through 2024 → 814 (25Q1) → 13,002 (25Q3) → 36,090 (25Q4)). Therefore raw alert *counts* are not comparable across the break.

**Headline metric — oblast-hours under alert.** To be regime-robust we measure *time under alert*, not counts. Each oblast is placed on a 10-minute occupancy grid spanning the war; for each alert interval the corresponding oblast×bins are set true (overlapping raion/hromada alerts inside an oblast therefore merge). Interval length is capped at 24 h before gridding (1,117 rows exceed 24 h — stuck-siren artifacts, max ~603 days). National load = Σ over oblasts of active-bin-hours per day. The monthly series shows no discontinuity at the Dec-2025 break, validating the normalization. Builders: `src/build_panel.py` → `panel_oblast_daily.csv`, `panel_raion_daily.csv`, `panel_national_daily.csv`.

---

## 1. Statistical toolbox (`src/lib_stats.py`)

| Tool | Implementation | Used for |
|---|---|---|
| OLS + standard errors | Normal equations via `pinv`; classical σ²(XᵀX)⁻¹; returns β, SE, t, R² | All regressions |
| Poisson / Logistic GLM | Iteratively reweighted least squares (IRLS), log / logit link | Hazard models |
| AUC | Normalized Mann-Whitney U: (R₊ − n₊(n₊+1)/2)/(n₊n₋), tie-corrected ranks | Classifier quality |
| Permutation test | Shuffle the focal variable B = 20,000×, refit, two-sided empirical p = #{|β\*| ≥ |β̂|}/B | Small-n / non-normal significance |
| Diebold-Mariano | Loss differential dₜ = |e₁ₜ|−|e₂ₜ|; Newey-West HAC variance at lag = horizon; DM = d̄/√(V̂); N(0,1) | Forecast comparison |
| Block / cluster bootstrap | Resample blocks (forecast skill) or whole dates (AUC) with replacement; percentile CI | Interval estimates |

Why permutation and DM rather than textbook t-tests: oblast n is small (24) and daily series are autocorrelated, so classical SEs understate uncertainty. Permutation makes no distributional assumption; DM with HAC variance corrects for the autocorrelation that h-step forecast errors necessarily carry.

---

## 2. Pillar 1 — where is it dangerous

### 2a. Oblast level (`src/pillar1_danger.py`)
- **Outcome:** z(log mean oblast-hours/day), n = 24 (Luhansk dropped — occupied, permanent-siren-excluded, ~no data).
- **Predictors (standardized):** distance to front; industrial/logistics (analyst-coded 0/1); population; population density. Covariate sources: population/area = State Statistics Service of Ukraine 2022; centroids and a 9-point contact-line anchor set are analyst-constructed (documented in the script); front distance = min great-circle distance from oblast centroid to an anchor.
- **Estimator/test:** standardized OLS; **permutation test** (20k) per coefficient.
- **Results:** R² = 0.92. Front distance β = −0.89, **perm-p < 0.0001** (alone explains 86%, r = −0.93). Industrial β = −0.08 (p = 0.81), population β = +0.28 (p = 0.39), density β = −0.20 (p = 0.47) — **none significant**. Only front distance survives. (An earlier OLS t-stat suggested a population effect; the permutation test overturned it — small-n SE artifact.)

### 2b. Raion level (`src/raion_geo.py`, `src/pillar1_raion.py`)
- **Geocoding:** raion centroids computed from the dataset's own `example/ukr_admin2.geojson` (139 raions; mean of boundary vertices — adequate for distance-to-front, not area-weighted). Front distance as above. 115 of 139 raions matched a burden record.
- **Window:** Dec 2025–Jun 2026 only (the raion-level era; before that raion alerts are ~absent). 210 days.
- **Spec:** standardized OLS of z(log mean hours/day) on front distance and log area; permutation tests. Plus a within-oblast specification adding oblast fixed-effect dummies.
- **Results:** front β = −0.955, **perm-p < 0.0001**; log area β = −0.04 (p = 0.69, n.s.). **Within-oblast** (oblast FE) front β = −0.586 — the gradient survives *inside* oblasts, isolating proximity from oblast-level confounds (resolves the oblast-level collinearity caveat).

---

## 3. Pillar 2 — temporal structure

### 3a. National, 4-year (`src/pillar2_temporal.py`)
- **Winter effect:** OLS of log(national hours+1) on linear+quadratic time trend and 11 month dummies (baseline July). Result: winter months ≈ 0 vs July (Dec −3%, Jan −2%) — no seasonal elevation after detrending.
- **Diurnal:** distribution of alert *onset* hour. Peak ≈ 18:00 UTC (~21:00 Kyiv). Early-war vs late-war night share 31% → 31% (no shift).
- **Burstiness/persistence:** rolling 60-day coefficient of variation (0.8 → 0.25), Gini (0.35 → 0.12), and lag-1 autocorrelation (0 → ~0.4) of daily load.
- **Trend test (the rigorous one):** the rolling-window slope is invalid (overlapping windows inflate t). We instead compute CV on **18 non-overlapping quarters** and test the trend by **Spearman rank correlation with a permutation null**: ρ = −0.85, **perm-p < 0.0001**. Burstiness genuinely fell.

### 3b. Raion level — spatial decomposition (`src/pillar2_raion.py`)
- **Window:** Dec 2025–Jun 2026 (district era). For each raion, daily occupancy over the window → share of days under alert and day-to-day CV.
- **Results:** corr(distance, share-of-days-under-alert) = −0.963; corr(distance, CV) = +0.953. Near front (<100 km): 95% of days under alert, CV 0.69 (constant). Deep rear (>300 km): 34% of days, CV 2.46 (bursty). This explains the national smoothing: load concentrates on constantly-hit front raions.
- **Within-era trend:** OLS of total raion-hours/day on time → −75 raion-hours/day per month, t = −7.6 (post-peak decline; the 4-year escalation itself is national, `figures/01`).

---

## 4. Pillar 3 — prediction

### 4a. National intensity forecast (`src/pillar3_hazard.py`)
- **Model — non-stationary self-exciting (log-linear):** predict log(load+1) at horizon h from, at day t: log load lags {1,2,3,7,14}; rolling means of log load over 7 and 28 days (self-excitation); annual season sin/cos(day-of-year); linear trend. Fit by OLS.
- **Protocol:** expanding-window out-of-sample over the last 200 test days; refit at each origin; horizons h = 1 and 7.
- **Baselines:** naive (last value), seasonal-naive (value 7 days back), MA7.
- **Results (MAE, oblast-hours/day):** 1-day model 27.8 vs MA7 30.8 vs seasonal-naive 44.2; 7-day 30.9 vs MA7 33.8 vs 44.2.
- **Significance — Diebold-Mariano (Newey-West HAC, lag = h):** vs MA7, 1-day **p = 0.004**, 7-day **p = 0.015**; vs seasonal-naive p < 0.0001 both. Block-bootstrap skill CI vs MA7 ≈ +2…+15%. The model genuinely beats every baseline; widening to 7 days does not raise skill (so the *level* is forecastable, not more so at a week).

### 4b. Per-unit next-day hazard (`src/pillar3_hazard.py`, `src/pillar3_raion.py`)
- **Spec:** logistic (IRLS) for P(heavy alert tomorrow) from own recent load (lag1, 7-day mean), national load, distance to front, season; strict temporal 80/20 split.
- **Results:** oblast pooled OOS **AUC 0.92** (cluster-bootstrap 95% CI 0.90–0.94); **rear oblasts (>300 km) AUC 0.70** (CI 0.60–0.80) — the honest non-saturated test (corrected up from a mis-sliced 0.61 in an earlier draft). Raion pooled **AUC 0.90**. Interpretation: where the front stays hot is highly predictable; novel rear strikes are near an exogenous ceiling.

### 4c. Burst warning horizon (`src/pillar3b_burst_horizon.py`)
- **Question:** can we predict a burst *within* N days even if not the exact day?
- **Burst definition:** national load above its trailing-60-day q-th percentile (swept q = 0.80 / 0.90 / 0.95 = heavy day / strong spike / rare mass attack).
- **Spec:** logistic on recent load, recency (days since last burst, count in last 14 d), season, trend; temporal 80/20 split; target = ≥1 burst in t+1..t+N; horizons N ∈ {1,2,3,5,7,10,14}.
- **Result:** AUC does **not** rise with horizon. Rare mass attacks (q95): AUC ≈ 0.5 at every horizon (0.51 → 0.47 → 0.40 at 14 d). Strong spikes (q90): ~0.6, flat. **Conclusion: a 7-day window does not rescue burst prediction** — the genuine surprise attack is unpredictable at any horizon.

---

## 5. Pillar 4 — a stockpile / integrate-and-fire model of rear salvos (`src/pillar4_stockpile.py`)

**Structural idea.** The adversary accumulates munitions at rate r/day and fires salvos into the rear. Predictions: **H1 (accumulation)** salvo size ∝ gap since last salvo; **H2 (depletion)** gap to next salvo ∝ size of this one; plus a characteristic refill period **K**.

**Salvo extraction.** Deep-rear series = Σ hours over oblasts >300 km from front (10 oblasts), daily, 4-year. Adaptive baseline = trailing 30-day median; robust spike score z = (load − baseline)/(1.4826·MAD). A day is a burst if z > 3 and load > 60th percentile. Consecutive burst days (merging gaps ≤ 1 day) form one **salvo**; size = peak rear-hours, gap = days between salvo starts. **107 salvos** detected; **K = 8 days median** (14 mean), right-skewed.

**Confound and fix.** Over the war salvos grew bigger *and* more frequent, so size and gap both trend — biasing the raw test. Both regressions therefore include a smooth time control (years + years²); permutation tests shuffle the focal predictor and refit the full model (20k).

**Results.**
- **H1 accumulation — not supported.** peak ~ gap (trend-controlled): slope +0.11, t = 1.05, **perm-p = 0.30**. Waiting longer does not yield a bigger salvo.
- **H2 depletion — supported.** next-gap ~ peak (trend-controlled): slope +0.22, t = 2.49, **perm-p = 0.013**, R² = 0.08. A bigger salvo is followed by a longer pause.

**Interpretation.** The stockpile *depletes* (large salvo → longer recovery) but does not *accumulate to a threshold* (longer wait ≠ bigger salvo); salvo size appears decision/target-driven rather than set by accumulation time. The effect is real but modest (R² = 0.08) on n = 106 inter-salvo pairs.

---

## 6. Software, reproducibility, limitations

- **Software:** Python + NumPy + pandas + matplotlib only. All estimators/tests hand-implemented in `src/lib_stats.py`. The collector uses Telethon; analysis needs no network. One command (`run_all.py`) reruns the pipeline from the canonical dataset.
- **Limitations:** (i) covariates — oblast population/area are real (State Statistics Service); front-line distance and the industrial flag are analyst-constructed and the front line is treated as **static** though it moved; raion **population** is unavailable, so the raion regression tests distance and size only. (ii) n = 24 oblasts limits power/collinearity at oblast level (mitigated at raion level + within-oblast FE). (iii) per-unit hazard uses full-sample feature scaling (target split is strictly temporal). (iv) salvo detection thresholds are reasonable but discretionary; the stockpile result is modest and should be read as suggestive. (v) raion analyses cover only the district-level era (Dec 2025–Jun 2026); national-trend claims use the full four years.

## 7. Figure index
01 national monthly load · 02 oblast geography · 03 diurnal/weekly · 04 duration · 06 oblast danger drivers · 07 danger 2022 vs 2026 · 08 seasonality · 09 burstiness · 10 forecast backtest · 11 raion danger vs front · 12 within-oblast · 13 raion geography · 14 raion burstiness decomposition · 15 raion-era trend · 16 burst warning horizon · 17 rear salvos · 18 stockpile model.
