# Future research — rear-burst mechanism (parked)

Recorded 2026-06-29. Spun off from Pillar 4 (`src/pillar4_stockpile.py`). Not in current scope; pick up later.

## The finding that motivates this

A stockpile / integrate-and-fire model of rear salvos (deep-rear oblasts >300 km from the front, 107 salvos over 4 years, median refill **K ≈ 8 days**) is **asymmetric**:

- **H1 accumulation — NOT supported.** A longer wait since the last salvo does **not** predict a bigger next salvo (peak ~ gap, trend-controlled: slope +0.11, perm-p = 0.30).
- **H2 depletion — supported.** A bigger salvo **is** followed by a longer pause (next-gap ~ peak, trend-controlled: slope +0.22, perm-p = 0.013, R² = 0.08).

So the stockpile visibly *depletes* but does not *accumulate-to-threshold*. Why?

## Leading explanation to formalise — the constraint model (size = decision, gap = constraint)

Inventory model. Munitions accumulate at rate r/day: `I_t = I_{t-1} + r − spend_t`. The commander **chooses** salvo size `S_i` for operational reasons (targets, weather, political effect) and fires when `I ≥ S_i`. This single assumption reproduces the asymmetry exactly:

- `S_i` is exogenous to the *prior* gap (it is willed, not accumulated) → **H1 null**.
- Refilling what was *spent* at rate r takes time ∝ `S_i`, so `gap_{i+1}` rises with `S_i` → **H2 positive**.

Key idea: refilling links the gap to the **previous** salvo (what was spent), not the next salvo to the gap. **To do:** write this as an estimable state-space / inventory model (latent `I_t`, production r, decision rule for `S_i`), and fit it (e.g., MLE or particle filter); estimate r and the buffer size; compare to the reduced-form regressions.

## The three directions worth pursuing (user-flagged)

### 1. Drones vs missiles (decompose the salvo by weapon type)
Hypothesis: Shaheds are produced/launched near-continuously and cheaply; ballistic/cruise missiles are scarce and saved for big combined strikes. A "big salvo" is missile-heavy and depletes the scarce component → long rebuild (H2); salvo size depends on the chosen weapon mix (a decision) not on waiting time (H1 null). The asymmetry may be **entirely a scarce-missile effect** masked by abundant drones.
- **Test:** estimate H1/H2 separately for a drone-load proxy and a missile-load proxy; predict H2 is carried by the missile component, H1 stays null for both.
- **Blocker:** alert data has no weapon labels → needs the munitions data below.

### 2. The constraint model that explains bursts
As above — formalise and fit the inventory/feasibility model; test whether it predicts the *shape* of the gap distribution (right-skewed, K ≈ 8 d) and the H1-null/H2-positive signature jointly. Connect to the burst-horizon negative result (a decision-driven size makes within-N-day burst prediction near-impossible — `src/pillar3b_burst_horizon.py`).

### 3. Use actual launch counts, not alerts
The current proxy is rear **alert-hours**, which conflates munitions with air-defence response, geography, and number of oblasts threatened. The right signal is the **actual number of drones and missiles launched (and intercepted) per night**.
- **Candidate sources:** Ukrainian Air Force (Повітряні Сили ЗСУ) nightly Telegram/Facebook reports (launched / shot down, by type: Shahed, Kh-101, Iskander, Kalibr, Kh-22, etc.); Defense Express / monitoring trackers; possible structured datasets on GitHub/Kaggle. Acquire, verify (same independent-check discipline as the alerts dataset), and build a daily `(date, drones_launched, drones_down, missiles_launched_by_type, missiles_down)` panel.
- **Payoff:** re-run the stockpile model on real munitions counts; cleanly separate H1/H2 by weapon; measurement noise in "size" largely removed (which currently biases H2 toward zero and may null H1).

## Falsification tests to run (quick, on existing alert data)
1. **Launch-capacity cap** → salvo-size distribution should show a hard ceiling, not a fat right tail. (Plot/inspect the size distribution.)
2. **Inventory model** → H2 should be carried mainly by the *largest* salvos; excluding the top few should weaken it.
3. **Nonlinear accumulation** → a real-but-small H1 effect should appear only over *long* gaps (upper tail), even with a flat mean slope. (Quantile/spline of size on gap.)

## Honest caveats to carry forward
- "Size" = rear alert-hours is a noisy proxy (attenuates H1; biases H2 toward 0 → H2 may be stronger than measured).
- Only salvos above a detection threshold are observed (small accumulations censored) → H1 may be underpowered, not truly null.
- H2 could partly reflect campaign-then-lull lumpiness beyond literal stockpile depletion (smooth-trend control only).
- Salvo detection thresholds (z>3 on a 30-day MAD baseline; merge gaps ≤1 day; >300 km rear cutoff) are discretionary — robustness sweep needed.
