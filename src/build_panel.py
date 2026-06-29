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

# raion x day — overlap-merged via a 10-min occupancy grid, exactly like oblast,
# so hours/day is bounded by 24 (the old "sum of durations" double-counted overlaps
# and attributed cross-midnight alerts to the start day, yielding >24 h/day).
rd = df[df.level=="raion"].copy()
rd["rk"] = rd.oblast.astype(str) + "||" + rd.raion.astype(str)
rks = sorted(rd.rk.unique()); ridx = {k:i for i,k in enumerate(rks)}
rgrid = np.zeros((len(rks), nbins), dtype=bool)
rs = ((rd.s - t0).dt.total_seconds() // BIN).astype(int).values
rf = ((rd.f - t0).dt.total_seconds() // BIN).astype(int).values + 1
rk_i = rd.rk.map(ridx).values
for k,a,b in zip(rk_i, rs, rf):
    if b>a: rgrid[k, a:b] = True
ndays_full = nbins // bins_per_day
cube = rgrid[:, :ndays_full*bins_per_day].reshape(len(rks), ndays_full, bins_per_day)
hours_rd = cube.sum(axis=2) * (BIN/3600.0)               # (n_raion, n_day), each <= 24
day_labels = t0 + pd.to_timedelta(np.arange(ndays_full)*86400, unit="s")
ii, jj = np.where(hours_rd > 0)
ra = pd.DataFrame({"oblast":[rks[i].split("||")[0] for i in ii],
                   "raion":[rks[i].split("||")[1] for i in ii],
                   "date": day_labels[jj], "hours": hours_rd[ii,jj]})
rst = rd.assign(date=rd.s.dt.floor("D")).groupby(["oblast","raion","date"]).size().rename("n_starts").reset_index()
ra = ra.merge(rst, on=["oblast","raion","date"], how="left").fillna({"n_starts":0})
ra.to_csv(P/"panel_raion_daily.csv", index=False)
assert ra.hours.max() <= 24.0001, f"raion hours/day exceeds 24: {ra.hours.max()}"

print("panels written:")
print(" oblast-daily:", ob.shape, "| dates", ob.date.min().date(), "->", ob.date.max().date())
print(" national-daily:", nat.shape)
print(" raion-daily:", ra.shape, "| raions:", ra.raion.nunique())
print("\nnational mean hours/day:", round(nat.hours.mean(),1), "| mean oblasts active/day:", round(nat.n_oblasts_active.mean(),1))
