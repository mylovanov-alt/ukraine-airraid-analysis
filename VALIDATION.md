# Validation by synthetic ground truth

We stress-tested the whole analysis by feeding it **synthetic datasets with a known answer**, each engineered to make one real finding *flip*, then ran the **unmodified pipeline** and checked that (a) the analysis recovered the planted truth and (b) the `findings.py` consistency guard fired the warning banner. Three cases were generated and run in isolated copies (`synthetic_tests/caseA|B|C/`), in parallel.

| Case | Synthetic ground truth | Expected | Pipeline produced | Guard banner |
|---|---|---|---|---|
| **A — geography reversed** | alert burden *rises* with distance to front (rear most-alerted) | front coefficient no longer significantly negative | raion `front_beta = +1.0`; oblast `front_beta = +0.97`; perm-p = 0.0; top raions all far-western | ✅ "Distance-to-front is NO LONGER the dominant significant driver" |
| **B — burstiness rising** | national load gets *spikier* over time (smooth early, bursty late) | Spearman rho positive | `spearman_rho = +0.95`, perm-p = 0.0; quarterly CV 0.21 → 1.21 | ✅ "Burstiness is NO LONGER falling" |
| **C — stockpile accumulates** | rear salvo *size ∝ gap* since previous salvo | H1 supported (slope>0, p<0.05) | `H1_slope = +0.548`, perm-p = 0.003 (n=25 salvos); trend-controlled fit recovered it | ✅ "Stockpile ACCUMULATION (H1) is NOW supported" |

**All three PASS.** The estimators recover the correct *direction and significance* from data alone; the guard is genuinely data-driven, not hard-coded to the real-world conclusion.

## What each case validates
- **A** — the driver regression (oblast and raion) and its permutation test correctly invert when the front-distance gradient is inverted.
- **B** — the burstiness instrument (quarterly CV of national daily oblast-hours; Spearman-vs-time with a permutation null) recovers the trend *direction*, not a fixed sign.
- **C** — the stockpile model's salvo detector plus its **trend-controlled** permutation test recover a true size∝gap signal when present. Case C also reproduced the escalation confound (raw H1 negative, trend-controlled H1 positive), confirming why the time control is necessary.

## Useful finding from Case A
The guard's `front_dominant` flag keys off the **oblast-level** driver regression (`stats_summary.json`), so flipping only the raion geography would change `pillar1_raion_summary.json` without firing the banner. Reversing geography at both levels (as Case A did) fires it. A future hardening step: also key the guard on the raion-level `front_perm_p`.

## How to reproduce
Each case folder holds a `gen.py` that writes a synthetic `data/canonical/official_data_en.csv`. To re-run a case in isolation: copy `pipeline/` next to it, drop the synthetic CSV into `data/canonical/`, `python3 run_all.py --no-reports`, then `python3 src/findings.py`. (The heavy run artifacts — copied `src/`, the boundary geojson, intermediate data and figures — are not kept in the repo; the generators are.)
