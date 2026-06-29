#!/usr/bin/env python3
"""Synthetic dataset generator — CASE C: "stockpile DOES accumulate".

Ground truth we inject: REAR salvos follow  size proportional to gap.
The longer the wait since the previous deep-rear salvo, the BIGGER the next one.

Salvo detection in src/pillar4_stockpile.py runs on the DEEP-REAR series =
sum of oblast-hours/day over oblasts whose hardcoded centroid is >300 km from the
front (set fixed in pillar1_danger.py). That set is exactly these 10 oblasts:
  Vinnytska, Volynska, Zhytomyrska, Zakarpatska, Ivano-Frankivska,
  Lvivska, Rivnenska, Ternopilska, Khmelnytska, Chernivetska.
A salvo's SIZE = peak rear oblast-hours on the spike day. One oblast under a full
24 h alert contributes 24 oblast-hours, so we set salvo magnitude by choosing how
many of the 10 rear oblasts go under a full-day alert simultaneously on the spike
day:  rear oblast-hours on spike day ~= n_oblasts * 24.

We therefore place salvos at chosen dates with
  n_oblasts(salvo k)  proportional to  gap_prev(salvo k)   (days since previous salvo)
which makes peak ∝ gap_prev  ->  H1 (accumulation) strongly POSITIVE.

To beat the trend control (the model regresses out years + years^2), the SEQUENCE
of gaps is SHUFFLED across the 2022->2026 span so that gap (hence size) is
orthogonal to calendar time — the accumulation signal is not just escalation.

Between salvos the rear is kept QUIET: only a sparse trickle of short low-magnitude
alerts so the 30-day rolling-median baseline stays low and the spikes are detected.

Front-line oblasts get ordinary oblast-level alerts throughout the war so the rest
of the pipeline (national series, drivers, hazard, burst-horizon) has data to run.
A block of raion-level rows in 2025-12-01..2026-06-28 lets the raion stages run.
"""
import csv, random
from datetime import datetime, timedelta, timezone

random.seed(20260629)
OUT = "data/canonical/official_data_en.csv"

START = datetime(2022, 3, 15, tzinfo=timezone.utc)
END   = datetime(2026, 6, 28, tzinfo=timezone.utc)

def iso(dt): return dt.strftime("%Y-%m-%d %H:%M:%S+00:00")

rows = []  # (oblast, raion, hromada, level, started_at, finished_at, source)
def add(oblast, started, finished, level="oblast", raion="", hromada=""):
    rows.append((oblast, raion, hromada, level, iso(started), iso(finished), "synthetic"))

# ---------------------------------------------------------------------------
# 1) DEEP-REAR oblasts: salvos with size proportional to gap-since-previous.
# ---------------------------------------------------------------------------
REAR = ["Vinnytska oblast","Volynska oblast","Zhytomyrska oblast","Zakarpatska oblast",
        "Ivano-Frankivska oblast","Lvivska oblast","Rivnenska oblast","Ternopilska oblast",
        "Khmelnytska oblast","Chernivetska oblast"]

# Build a salvo schedule. We pick a set of gap lengths spanning a wide range, then
# SHUFFLE their order in time so size (∝ gap) is decoupled from calendar trend.
# gaps in days; we use a spread that keeps salvos clearly separated (>= detection-safe).
gaps_pool = [12, 16, 20, 24, 28, 32, 36, 40, 44, 48,
             14, 18, 22, 26, 30, 34, 38, 42, 46, 50,
             15, 25, 35, 45]                     # 24 salvos
random.shuffle(gaps_pool)

# magnitude rule: n_oblasts under full-day alert = round(gap / 5), clamped to 1..10.
# (gap 12 -> ~2 oblasts -> peak ~48 h ; gap 50 -> 10 oblasts -> peak ~240 h.)
def n_oblasts_for_gap(gap):
    return max(1, min(len(REAR), round(gap / 5.0)))

salvo_log = []
cur = START + timedelta(days=40)   # first salvo after warm-up so baseline exists
prev = None
for gap in gaps_pool:
    if prev is not None:
        cur = prev + timedelta(days=gap)
    if cur > END - timedelta(days=10):
        break
    n_ob = n_oblasts_for_gap(gap)
    # spike day: n_ob rear oblasts each under a full ~24h alert (00:05 -> +24h capped)
    day0 = cur.replace(hour=0, minute=5, second=0)
    chosen = REAR[:n_ob]   # deterministic subset; identity of oblasts irrelevant to the sum
    for ob in chosen:
        # one long alert that the pipeline caps at 24h => ~24 oblast-hours that day
        add(ob, day0, day0 + timedelta(hours=23, minutes=50))
    gap_prev = gap if prev is not None else None
    salvo_log.append((cur.date().isoformat(), gap_prev, n_ob, round(n_ob*24,0)))
    prev = cur

# Quiet rear background: a LOW but EVERY-DAY load so the rolling-median baseline is a
# few oblast-hours and the 60th-percentile sits above the background — otherwise the
# detector (z>3 & v>pct60) would flag every faintly-nonzero day. Each day, a few rear
# oblasts get one short (~30-90 min) alert, giving a smooth ~3-6 oblast-hours/day floor
# that the 48-240 h salvos tower far above. Salvo days are skipped (handled above).
salvo_days = {s[0] for s in salvo_log}   # 'YYYY-MM-DD' strings of spike days
d = START
while d < END:
    if d.date().isoformat() not in salvo_days:
        k = random.randint(2, 4)
        for ob in random.sample(REAR, k):
            hh = random.choice([8, 10, 12, 14, 16, 18])
            t = d.replace(hour=hh, minute=random.choice([0, 15, 30, 45]), second=0)
            dur = random.choice([30, 45, 60, 75, 90])
            add(ob, t, t + timedelta(minutes=dur))
    d += timedelta(days=1)

# ---------------------------------------------------------------------------
# 2) FRONT / near-front oblasts: ordinary oblast-level alerts across the war so
#    national series, drivers, temporal, hazard, burst-horizon stages have data.
# ---------------------------------------------------------------------------
FRONT = ["Kharkivska oblast","Donetska oblast","Zaporizka oblast","Dnipropetrovska oblast",
         "Sumska oblast","Khersonska oblast","Mykolaivska oblast","Poltavska oblast",
         "Kyivska oblast","Kyiv City","Odeska oblast","Chernihivska oblast",
         "Kirovohradska oblast","Cherkaska oblast"]

d = START
while d < END:
    # 2-5 front oblasts each day get one or two alerts of 0.5-4h, nighttime-weighted
    k = random.randint(2, 5)
    for ob in random.sample(FRONT, k):
        nstart = random.randint(1, 2)
        for _ in range(nstart):
            hh = random.choice([1, 2, 3, 20, 21, 22, 23, 0, 4])  # some night (Kyiv) weighting
            mm = random.choice([0, 10, 20, 30, 40, 50])
            t = d.replace(hour=hh % 24, minute=mm, second=0)
            dur = random.choice([30, 45, 60, 90, 120, 180, 240])
            add(ob, t, t + timedelta(minutes=dur))
    d += timedelta(days=1)

# ---------------------------------------------------------------------------
# 3) RAION-level rows for the recent regime (2025-12-01 .. 2026-06-28) so the
#    raion stages run. Use front oblasts with a couple of raions each.
# ---------------------------------------------------------------------------
RAIONS = {
    "Kharkivska oblast": ["Kharkivskyi raion", "Iziumskyi raion"],
    "Dnipropetrovska oblast": ["Dniprovskyi raion", "Kryvorizkyi raion"],
    "Donetska oblast": ["Pokrovskyi raion", "Kramatorskyi raion"],
    "Zaporizka oblast": ["Zaporizkyi raion", "Polohivskyi raion"],
    "Sumska oblast": ["Sumskyi raion", "Konotopskyi raion"],
}
d = datetime(2025, 12, 1, tzinfo=timezone.utc)
rend = datetime(2026, 6, 28, tzinfo=timezone.utc)
while d < rend:
    for ob, raions in RAIONS.items():
        if random.random() < 0.6:
            r = random.choice(raions)
            hh = random.choice([1, 2, 3, 21, 22, 23, 0])
            t = d.replace(hour=hh % 24, minute=random.choice([0, 15, 30, 45]), second=0)
            dur = random.choice([30, 45, 60, 90, 120])
            add(ob, t, t + timedelta(minutes=dur), level="raion", raion=r)
    d += timedelta(days=1)

# ---------------------------------------------------------------------------
# write
# ---------------------------------------------------------------------------
rows.sort(key=lambda r: r[4])
with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["oblast","raion","hromada","level","started_at","finished_at","source"])
    w.writerows(rows)

print(f"wrote {len(rows)} rows to {OUT}")
print(f"salvos placed: {len(salvo_log)}")
print(" date         gap_prev  n_ob  peak_hours(approx)")
for dt, gp, nob, pk in salvo_log:
    print(f"  {dt}   {str(gp):>4}    {nob:>3}   {pk}")
# quick sanity: correlation of gap_prev vs peak among salvos with a gap
import statistics
pairs = [(gp, pk) for _, gp, nob, pk in salvo_log if gp is not None]
if len(pairs) > 2:
    gs = [p[0] for p in pairs]; ps = [p[1] for p in pairs]
    mg, mp = statistics.mean(gs), statistics.mean(ps)
    cov = sum((g-mg)*(p-mp) for g,p in pairs)
    vg = sum((g-mg)**2 for g in gs); vp = sum((p-mp)**2 for p in ps)
    print(f"\ninjected corr(gap_prev, peak) = {cov/((vg*vp)**0.5):.3f}  (should be ~+1)")
