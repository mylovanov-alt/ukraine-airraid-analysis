#!/usr/bin/env python3
"""Build reusable daily panels from the canonical dataset.

oblast x day  : hours_under_alert (overlap-merged via 10-min grid), night_hours
                (Kyiv 22:00-06:00), n_starts. Full war period.
raion  x day  : hours_under_alert (summed capped durations; overlaps negligible at
                raion level), n_starts. Useful for the recent raion regime.
national daily: total oblast-hours, n_starts, n_oblasts_active.

Outputs to data/processed/.
"""
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parent.parent
P = ROOT/"data/processed"; P.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(ROOT/"data/canonical/official_data_en.csv")
df["s"] = pd.to_datetime(df["started_at"], utc=True)
df["f"] = pd.to_datetime(df["finished_at"], utc=True)
df = df[df.f > df.s].copy()
df["f"] = np.minimum(df["f"], df["s"] + pd.Timedelta(hours=24))   # cap stuck sirens

BIN = 600
t0 = pd.Timestamp("2022-03-15 00:00:00", tz="UTC")
tmax = df.f.max().ceil("D")
nbins = int((tmax - t0).total_seconds() // BIN) + 1
obl = sorted(df.oblast.unique()); oidx = {o:i for i,o in enumerate(obl)}
grid = np.zeros((len(obl), nbins), dtype=bool)
s_i = ((df.s - t0).dt.total_seconds() // BIN).astype(int).values
f_i = ((df.f - t0).dt.total_seconds() // BIN).astype(int).values + 1
o_i = df.oblast.map(oidx).values
for o,a,b in zip(o_i, s_i, f_i):
    if b>a: grid[o, a:b] = True

bins_per_day = 86400 // BIN
bin_time = t0 + pd.to_timedelta(np.arange(nbins)*BIN, unit="s")
day = bin_time.floor("D")
hour_utc = bin_time.hour
# Kyiv night = 22:00-06:00 local = 19:00-03:00 UTC
night_mask = (hour_utc>=19) | (hour_utc<3)

# oblast x day
recs=[]
days_index = pd.DatetimeIndex(day)
for o,name in enumerate(obl):
    active = grid[o]
    s_all = pd.Series(active*(BIN/3600.0), index=days_index)
    s_night = pd.Series((active & night_mask)*(BIN/3600.0), index=days_index)
    hrs = s_all.groupby(level=0).sum()
    nht = s_night.groupby(level=0).sum()
    d = pd.DataFrame({"oblast":name,"date":hrs.index,"hours":hrs.values,"night_hours":nht.values})
    recs.append(d)
ob = pd.concat(recs, ignore_index=True)
# n_starts per oblast-day
st = df.assign(date=df.s.dt.floor("D")).groupby(["oblast","date"]).size().rename("n_starts").reset_index()
ob = ob.merge(st, on=["oblast","date"], how="left").fillna({"n_starts":0})
ob.to_csv(P/"panel_oblast_daily.csv", index=False)

# national daily
nat = ob.groupby("date").agg(hours=("hours","sum"), night_hours=("night_hours","sum"),
                             n_starts=("n_starts","sum"),
                             n_oblasts_active=("hours", lambda x:(x>0).sum())).reset_index()
nat.to_csv(P/"panel_national_daily.csv", index=False)

# raion x day (recent regime; summed capped durations)
rd = df[df.level=="raion"].copy()
rd["dur_h"] = (rd.f-rd.s).dt.total_seconds()/3600
rd["date"] = rd.s.dt.floor("D")
ra = rd.groupby(["oblast","raion","date"]).agg(hours=("dur_h","sum"), n_starts=("dur_h","size")).reset_index()
ra.to_csv(P/"panel_raion_daily.csv", index=False)

print("panels written:")
print(" oblast-daily:", ob.shape, "| dates", ob.date.min().date(), "->", ob.date.max().date())
print(" national-daily:", nat.shape)
print(" raion-daily:", ra.shape, "| raions:", ra.raion.nunique())
print("\nnational mean hours/day:", round(nat.hours.mean(),1), "| mean oblasts active/day:", round(nat.n_oblasts_active.mean(),1))
