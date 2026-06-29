# Ukraine air-raid alerts — a spatio-temporal danger & hazard analysis

A Python study of **4+ years of Ukrainian air-raid alerts** (275k events, 2022–2026) that asks three
questions a civilian and a planner actually care about: **where is it dangerous, how has that changed, and
can the next day/week be predicted?** AI was the primary engineering tool throughout; the cleaned transcript
lives at [`ai_log/conversation_log.md`](ai_log/conversation_log.md).

> Built for the AI Agentic Summer School 2026, Stage 2. Status: **v0.1, preliminary.**

## Headline results

1. **Danger = distance to the front.** Front-line distance alone explains 86% of the variance in per-oblast
   alert burden; population **density is irrelevant**; population has only a weak residual effect.
2. **The air war became a constant grind, not bigger waves.** Day-to-day burstiness fell while persistence
   rose — episodic strikes (2022–23) → near-constant pressure (2025–26).
3. **Intensity is predictable; novelty is not.** A self-exciting hazard model beats every naive baseline by
   +10–37% out-of-sample for next-day/next-week load, and predicts front-line hazard at AUC 0.92 — but
   genuinely novel rear strikes sit near an exogenous ceiling (AUC 0.61).

Full write-up: **`ANALYSIS.md`**. Dataset verification: **`VERDICT.md`**.

## The data is verified, not assumed

Before trusting the public dataset, the pipeline **independently re-collected the official @air_alert_ua
Telegram channel** and cross-checked: 0.9996 daily-count correlation, 98.7% of events matching within 60
seconds. `src/manual_check.py` emits clickable HTML lining up each Telegram post against its dataset row.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python src/fetch_canonical.py      # download the canonical dataset (~20 MB)
python src/build_panel.py          # build oblast/raion/national daily panels
python src/pillar1_danger.py       # danger map + driver regression   -> figs 06,07
python src/pillar2_temporal.py     # seasonality + burstiness          -> figs 08,09
python src/pillar3_hazard.py       # self-exciting forecast + hazard   -> fig 10
```

Independent verification (optional, needs Telegram credentials):

```bash
cp .env.example .env               # fill TG_API_ID / TG_API_HASH / TG_SESSION
python src/collect_airalert.py     # resumable, time-budgeted collector
python src/analyze.py              # parse + compare vs canonical -> VERDICT
python src/manual_check.py         # clickable day-by-day HTML proof
```

Getting `TG_SESSION`: log in once with a Telethon `StringSession` (api_id/api_hash from
https://my.telegram.org), then paste the printed session string into `.env`.

## Structure

```
src/        collectors, verification, lib_stats (pure-numpy GLMs), 3 pillar scripts
figures/    01..05 descriptive · 06,07 danger · 08,09 temporal · 10 forecast
data/       raw/ (collected) · canonical/ (fetched) · processed/ (panels, summaries)
ANALYSIS.md · VERDICT.md
```

## Notes

- No scipy / scikit-learn / statsmodels — OLS, Poisson & logistic IRLS, and AUC are implemented in
  pure numpy (`src/lib_stats.py`). Fewer dependencies, fully transparent.
- Oblast covariates and front-line coding are documented in `src/pillar1_danger.py`; limitations in
  `ANALYSIS.md`.

Data: [Vadimkin/ukrainian-air-raid-sirens-dataset](https://github.com/Vadimkin/ukrainian-air-raid-sirens-dataset)
(official source = @air_alert_ua). Licensed MIT.
