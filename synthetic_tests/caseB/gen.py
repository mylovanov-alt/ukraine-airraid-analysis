#!/usr/bin/env python3
"""Synthetic 'rising burstiness' generator.

Ground truth: the NATIONAL daily alert load becomes MORE bursty (spikier) over time.
Burstiness in a quarter = std/mean of daily national oblast-hours.

Design:
  - For each day, target a national total of oblast-hours with mean ~ constant
    across the whole span (so it is burstiness, not level, that trends).
  - EARLY quarters: spread that load smoothly across many oblasts every day with
    small day-to-day jitter -> low daily CV.
  - LATE quarters: deliver the same average load as rare large spikes (occasional
    very long / many-oblast days) separated by quiet days -> high daily CV.
  - A burstiness parameter b(t) ramps 0->1 over the span and controls the spike
    probability and spike magnitude.

We emit oblast-level alert intervals on a 10-min grid (matching the pipeline's BIN).
Each oblast-day's target hours are realised as one merged interval starting at a
random 10-min slot (duration capped at 24h). A few raion-level rows are added in
2025-12-01..2026-06-28 so downstream raion stages run.
"""
import numpy as np, pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT  = ROOT/"data/canonical/official_data_en.csv"
rng = np.random.default_rng(20260629)

OBLASTS = ['Cherkaska oblast','Chernihivska oblast','Chernivetska oblast',
 'Dnipropetrovska oblast','Donetska oblast','Ivano-Frankivska oblast',
 'Kharkivska oblast','Khersonska oblast','Khmelnytska oblast','Kirovohradska oblast',
 'Kyiv City','Kyivska oblast','Luhanska oblast','Lvivska oblast','Mykolaivska oblast',
 'Odeska oblast','Poltavska oblast','Rivnenska oblast','Sumska oblast',
 'Ternopilska oblast','Vinnytska oblast','Volynska oblast','Zakarpatska oblast',
 'Zaporizka oblast','Zhytomyrska oblast']
NOB = len(OBLASTS)

T0   = pd.Timestamp("2022-03-15 00:00:00", tz="UTC")
TEND = pd.Timestamp("2026-06-28 00:00:00", tz="UTC")
days = pd.date_range(T0, TEND, freq="D")
ndays = len(days)
BIN = 600          # 10 minutes, matches pipeline
SLOTS = 86400//BIN # 144 ten-min slots per day

# burstiness ramp 0 (smooth) -> 1 (spiky)
b = np.linspace(0.0, 1.0, ndays)

# Target national mean oblast-hours per day ~ roughly constant.
MEAN_NAT = 60.0   # ~ a few oblasts' worth of alert-hours per day on average

rows = []  # (oblast, raion, hromada, level, started_at, finished_at, source)

def emit_oblast_day(oblast, date, hours):
    """Realise `hours` of alert for one oblast on one day as a single grid-snapped
    interval (<=24h)."""
    hours = float(min(max(hours,0.0), 24.0))
    if hours <= 0: return
    nslots = int(round(hours*3600/BIN))
    nslots = max(1, min(nslots, SLOTS))
    start_slot = int(rng.integers(0, SLOTS - nslots + 1)) if nslots < SLOTS else 0
    s = date + pd.to_timedelta(start_slot*BIN, unit="s")
    f = s + pd.to_timedelta(nslots*BIN, unit="s")
    rows.append((oblast, "", "", "oblast",
                 s.strftime("%Y-%m-%d %H:%M:%S+00:00"),
                 f.strftime("%Y-%m-%d %H:%M:%S+00:00"), "official"))

for i, date in enumerate(days):
    bt = b[i]
    # Probability that today is a 'spike' day grows tiny->small as burstiness rises.
    # On non-spike days in late period, deliver very little (quiet); spikes carry the load.
    # In early period almost every day is a normal smooth day.
    p_spike = 0.02 + 0.18*bt          # late: ~20% of days are spikes
    smooth_frac = 1.0 - bt            # how much of the load is delivered smoothly
    # base smooth component: spread MEAN_NAT*smooth_frac across many oblasts, jittered
    smooth_total = MEAN_NAT * smooth_frac * rng.uniform(0.85, 1.15)

    is_spike = rng.random() < p_spike
    spike_total = 0.0
    if is_spike:
        # spike magnitude grows with burstiness; carries the load withheld from smooth days
        # so that the long-run mean stays ~ MEAN_NAT.
        # Expected spikes per day ~ p_spike, so each spike must carry ~ withheld/p_spike.
        withheld = MEAN_NAT * bt
        spike_total = (withheld / max(p_spike,1e-6)) * rng.uniform(0.7, 1.3)

    total = smooth_total + spike_total
    if total <= 0:
        continue

    # distribute `total` oblast-hours across oblasts:
    if is_spike:
        # concentrate in a few oblasts at high hours each (long/multiple alerts)
        k = int(rng.integers(3, 8))
        chosen = rng.choice(NOB, size=k, replace=False)
        per = total / k
        for oi in chosen:
            emit_oblast_day(OBLASTS[oi], date, min(per, 24.0))
    else:
        # smooth day: spread thin across many oblasts, small hours each
        k = int(rng.integers(8, NOB+1))
        chosen = rng.choice(NOB, size=k, replace=False)
        # dirichlet for mild variation but no big spikes
        w = rng.dirichlet(np.ones(k)*6.0)   # concentration -> even split
        for oi, wj in zip(chosen, w):
            emit_oblast_day(OBLASTS[oi], date, total*wj)

# --- a few raion-level rows in the recent window so raion stages run ---
RAIONS = [('Kharkivska oblast','Kharkivskyi raion'),
          ('Kharkivska oblast','Iziumskyi raion'),
          ('Donetska oblast','Kramatorskyi raion'),
          ('Dnipropetrovska oblast','Synelnykivskyi raion'),
          ('Sumska oblast','Sumskyi raion'),
          ('Zaporizka oblast','Zaporizkyi raion'),
          ('Chernihivska oblast','Nizhynskyi raion'),
          ('Odeska oblast','Odeskyi raion'),
          ('Kyivska oblast','Bilotserkivskyi raion'),
          ('Poltavska oblast','Poltavskyi raion')]
rwin = pd.date_range("2025-12-01", "2026-06-28", freq="D")
for date in rwin:
    # each day a handful of raion alerts
    nev = int(rng.integers(3, 9))
    for _ in range(nev):
        ob, ra = RAIONS[int(rng.integers(0, len(RAIONS)))]
        dur_h = float(rng.uniform(0.3, 4.0))
        nslots = max(1, int(round(dur_h*3600/BIN)))
        start_slot = int(rng.integers(0, SLOTS - nslots + 1))
        s = date + pd.to_timedelta(start_slot*BIN, unit="s")
        f = s + pd.to_timedelta(nslots*BIN, unit="s")
        rows.append((ob, ra, "", "raion",
                     s.strftime("%Y-%m-%d %H:%M:%S+00:00"),
                     f.strftime("%Y-%m-%d %H:%M:%S+00:00"), "official"))

df = pd.DataFrame(rows, columns=["oblast","raion","hromada","level","started_at","finished_at","source"])
df = df.sort_values("started_at").reset_index(drop=True)
OUT.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(OUT, index=False)
print("wrote", OUT, df.shape)
print("levels:\n", df.level.value_counts())

# quick sanity preview of the burstiness trend on the NATIONAL series
o = df[df.level=="oblast"].copy()
o["s"]=pd.to_datetime(o.started_at, utc=True); o["f"]=pd.to_datetime(o.finished_at, utc=True)
o["date"]=o.s.dt.floor("D")
o["hours"]=(o.f-o.s).dt.total_seconds()/3600.0
nat = o.groupby("date").hours.sum()
full = pd.Series(0.0, index=pd.date_range(T0, TEND, freq="D"))
full.loc[nat.index]=nat.values
q = full.resample("QS").apply(lambda x: x.std()/x.mean() if x.mean()>0 else np.nan).dropna()
print("\nquarterly CV (national daily hours):")
print(q.round(2).to_string())
qi=np.arange(len(q))
print("\noverall national mean hours/day:", round(full.mean(),1))
