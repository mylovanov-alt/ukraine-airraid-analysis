# Air-raid alerts in Ukraine — a spatio-temporal danger-and-hazard study

**Data:** canonical `Vadimkin/ukrainian-air-raid-sirens-dataset`, `official_data_en.csv` —
274,967 alerts, 2022-03-15 → 2026-06-28, 25 oblasts. **Independently verified** against the official
@air_alert_ua Telegram channel before use (see `VERDICT.md`): 0.9996 daily-count correlation, 98.7%
event match within 60s.

**Core method choice.** The dataset reports at **oblast level before Dec 2025** and **raion level after**,
so raw alert *counts* are not comparable across that break. The headline metric is therefore
**oblast-hours under alert**: each oblast is laid on a 10-minute occupancy grid, overlapping raion/hromada
alerts inside an oblast are merged, time-under-alert is summed, and interval lengths are capped at 24h to
remove stuck-siren artifacts. The Dec-2025 change leaves no visible discontinuity in the monthly series,
which validates the normalization.

The study has three pillars, framed as a non-stationary self-exciting point process.

## Pillar 1 — Where is it dangerous, and why

Standardized OLS of log mean oblast-hours/day on front-line distance, industrial status, population,
density (n = 24 oblasts, R² = 0.92):

| Predictor | Std. β | t | Verdict |
|---|---|---|---|
| Distance to front line | **−0.89** | −11.9 | dominant; explains 86% alone (r=−0.93) |
| Industrial/logistics | −0.08 | −0.8 | not separable from front (collinear) |
| Population | +0.28 | +2.8 | weak, fragile positive residual |
| Population density | −0.20 | −2.8 | ~zero univariately (r=−0.08) |

**Result:** danger is overwhelmingly **distance to the front**. Density is irrelevant (hypothesis
confirmed); population has only a weak residual pull (hypothesis partly refuted); industry can't be
disentangled from front proximity at oblast level. Danger ranking (Dnipropetrovska 18 h/day, Donetska 14,
Kharkivska 11, Sumska 10, Zaporizka 9) is stable and intensifying (Figs 06–07).

## Pillar 2 — Temporal structure

- **Winter intensification — refuted.** After detrending, no winter elevation in total alert-hours
  (Dec −3%, Jan −2%). Escalation is secular, not seasonal. (Winter *energy-grid* strikes are a targeted
  subset, not total load.)
- **Peak ~2am — partly.** Alert *onsets* peak in the **evening (~21:00 Kyiv)** — the launch window — not
  2am; the overnight feeling is *ongoing* alerts. Night-share of onsets did not rise over the war.
- **More pulsated over time — refuted and reversed.** Day-to-day burstiness **fell** (CV 0.8→0.25, Gini
  0.35→0.12) while persistence **rose** (lag-1 autocorr 0→~0.4). The air war shifted from **episodic waves
  (2022–23) to a constant, persistent grind (2025–26)** (Figs 08–09).

## Pillar 3 — Prediction as a self-exciting hazard

Reframe: don't predict "will there be an attack" (nationally ~always yes). Predict **intensity** and
**per-region hazard**. Expanding-window, out-of-sample.

- **National intensity** (log-linear self-exciting model: trend + season + lagged load). Beats every
  baseline at both horizons — **next-day MAE 27.8 vs 30.8 (MA7) / 44.2 (seasonal-naive); next-day +10% /
  +37% skill; next-week +9% / +30%.** This reverses an earlier naive attempt that found no skill — the
  difference is the spatio-temporal reframe and the persistent late-war regime (Fig 10).
- **Per-oblast next-day heavy-alert (>3h) hazard** (logistic). Pooled OOS **AUC 0.92**, but mostly
  "dangerous places stay dangerous." On **rear oblasts (>300 km) AUC 0.61** — the honest, non-saturated
  test: novel rear strikes are near an exogenous ceiling.

## Synthesis

*Where* is set by distance to the front and is stable (P1). The threat became a constant, persistent grind
(P2). That persistence makes *how much* and *whether the front stays hot* genuinely predictable (P3), while
truly novel events (rear strikes, daily spikes) stay near an exogenous ceiling.

## Caveats

- Oblast covariates: population/area from State Statistics Service of Ukraine (2022); front-distance and
  industrial coding are analyst-constructed and documented in `src/pillar1_danger.py`. Front line is
  treated as static (it moved over the war) — a known simplification.
- n = 24 oblasts limits power and creates collinearity (front vs industry vs population). Raion-level
  regression (needs raion geocoding) is the documented next step.
- Modeling is pure-numpy (IRLS GLMs) because scipy/sklearn/statsmodels were unavailable in the build
  environment; baselines bound achievable skill, so conclusions are robust to that.
- Per-oblast hazard uses full-sample feature scaling (mild) — target split is strictly temporal.

## Files
`src/build_panel.py` (panels) · `src/pillar1_danger.py` · `src/pillar2_temporal.py` ·
`src/pillar3_hazard.py` · `src/lib_stats.py` (numpy GLMs) · `figures/01..10` ·
`src/collect_airalert.py` + `src/analyze.py` + `src/manual_check.py` (independent verification) · `VERDICT.md`.
