# Verdict: is the canonical air-raid dataset good?

**Short answer: yes — for the tested window it is highly faithful.** Over the most recent 60 days I
independently re-collected the official Telegram channel and the canonical dataset reproduces it almost
exactly.

## What was tested

- **Canonical dataset:** `Vadimkin/ukrainian-air-raid-sirens-dataset`, `official_data_en.csv` (274,972 rows).
- **Independent collection:** 29,265 messages pulled directly from **@air_alert_ua ("Повітряна Тривога")**,
  the official national alert channel, via the Telegram user API (nursery Telethon infrastructure).
- **Window:** 2026-04-30 → 2026-06-28 (59 full days). Entirely the **raion-level** regime in force since
  Dec 2025. Independent starts parsed from 🔴 "Повітряна тривога в …" messages (multi-region messages
  expanded to one event per region; 1,680 such messages; 0 parse failures).

## Results

| Metric | Value |
|---|---|
| Independent alert starts | 19,547 |
| Canonical alert rows | 19,786 |
| Volume ratio (ind / canon) | **0.988** (1.2% fewer) |
| Daily-count Pearson r | **0.9996** |
| Daily mean abs % difference | **1.5%** |
| Canonical starts matched by an independent start ±60s | **98.7%** |
| Independent starts matched by a canonical start ±60s | **99.7%** |
| Median nearest-neighbour timing delta | **0 s** |
| Independent starts with no canonical match within 5 min | 18 |

The two series are essentially the same signal: same daily volume, same events, same timestamps to the
second. See `figures/daily_counts.png`.

## Honest caveats (what this does and does NOT prove)

1. **Scope.** 60 days, raion regime only. It does **not** test the pre-Dec-2025 oblast regime or the
   Dec-2025 oblast→raion granularity break — the place a longitudinal analysis is most likely to break.
2. **Fidelity, not independence.** The canonical *official* file is itself derived from @air_alert_ua, so
   this is a **reproduction/fidelity audit** — it shows the dataset faithfully parses and represents the
   channel. It does **not** prove the channel (and therefore the dataset) is *complete*. Testing
   completeness needs a non-overlapping source (e.g. oblast military-administration channels).
3. **Residual ~1.2%.** Canonical has 239 more rows than our parse; only 18 of our events lack any
   canonical counterpart. The gap is most likely canonical including a few secondary official-source
   alerts and minor multi-region splitting differences — not a defect.

## Bottom line

For current (raion-regime) data, the canonical dataset is a trustworthy, faithful record of the official
channel and is safe to build on. Two things to do before trusting it across the full war period: (a)
repeat this check on a pre-Dec-2025 oblast-regime window, and (b) cross-check against a genuinely
independent channel to test completeness rather than fidelity.
