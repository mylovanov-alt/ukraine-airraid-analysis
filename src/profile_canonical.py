#!/usr/bin/env python3
"""Descriptive time-series profiling of Ukraine air-raid alerts (canonical
Vadimkin official dataset).

Key design choice: the dataset switches from oblast-level (pre-Dec-2025) to
raion-level (after) alerting, so raw "alert counts" are NOT comparable over time.
We therefore build a regime-robust metric: an oblast x 10-minute occupancy grid
where overlapping raion/hromada alerts inside one oblast are merged. "Hours under
alert" is then comparable across the whole war. Interval lengths are capped at 24h
to neutralise stuck-siren artifacts (1,117 rows > 24h).

Outputs figures/*.png and data/processed/profile_summary.json
"""
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT/"figures"; FIG.mkdir(exist_ok=True)
(ROOT/"data/processed").mkdir(parents=True, exist_ok=True)

df = pd.read_csv(ROOT/"data/canonical/official_data_en.csv")
df["s"] = pd.to_datetime(df["started_at"], utc=True)
df["f"] = pd.to_datetime(df["finished_at"], utc=True)
df = df[df.f > df.s].copy()
CAP = pd.Timedelta(hours=24)
df["f"] = np.minimum(df["f"], df["s"] + CAP)

# ---------- oblast x 10-min occupancy grid ----------
BIN = 600  # seconds
t0 = pd.Timestamp("2022-03-15 00:00:00", tz="UTC")
tmax = df.f.max().ceil("D")
nbins = int((tmax - t0).total_seconds() // BIN) + 1
obl = sorted(df.oblast.unique()); oidx = {o:i for i,o in enumerate(obl)}
grid = np.zeros((len(obl), nbins), dtype=bool)
s_i = ((df.s - t0).dt.total_seconds() // BIN).astype(int).values
f_i = ((df.f - t0).dt.total_seconds() // BIN).astype(int).values + 1
o_i = df.oblast.map(oidx).values
for o, a, b in zip(o_i, s_i, f_i):
    if b > a: grid[o, a:b] = True

bins_per_day = 86400 // BIN
# bin -> calendar date
bin_dates = (t0 + pd.to_timedelta(np.arange(nbins)*BIN, unit="s"))
day_key = bin_dates.floor("D")

# national hours under alert (sum over oblasts of active bins) per day
oblast_hours_bin = grid.sum(axis=0) * (BIN/3600.0)          # oblast-hours per bin
nat = pd.Series(oblast_hours_bin, index=day_key).groupby(level=0).sum()
# any-alert share per bin (>=1 oblast active) for seasonality
any_active = grid.any(axis=0)

# ---------- FIG 1: monthly national oblast-hours under alert ----------
monthly = nat.resample("MS").sum()
fig,ax=plt.subplots(figsize=(12,4))
ax.bar(monthly.index, monthly.values, width=20, color="#c0392b")
ax.axvline(pd.Timestamp("2025-12-01",tz="UTC"), color="#333", ls=":", lw=1)
ax.text(pd.Timestamp("2025-12-05",tz="UTC"), monthly.max()*0.9, "oblast→raion\nreporting change", fontsize=8)
ax.set_title("National air-raid load by month — oblast-hours under alert (overlap-merged, regime-robust)")
ax.set_ylabel("oblast-hours under alert / month"); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
fig.tight_layout(); fig.savefig(FIG/"01_monthly_alert_load.png", dpi=120)

# ---------- FIG 2: geography — total hours under alert per oblast ----------
tot_hours = pd.Series(grid.sum(axis=1)*(BIN/3600.0), index=obl).sort_values(ascending=True)
fig,ax=plt.subplots(figsize=(9,7))
ax.barh(tot_hours.index, tot_hours.values, color="#2c3e50")
ax.set_title("Total hours under air-raid alert by oblast (2022-03 → 2026-06)")
ax.set_xlabel("cumulative hours under alert"); fig.tight_layout()
fig.savefig(FIG/"02_geography_oblast_hours.png", dpi=120)

# ---------- FIG 3: diurnal + weekday seasonality (national any-alert share) ----------
sec = (bin_dates.view("int64")//10**9)
hour = ((sec//3600) % 24)
dow  = bin_dates.dayofweek
diurnal = pd.Series(any_active).groupby(hour).mean()
weekday = pd.Series(any_active).groupby(dow).mean()
fig,(a1,a2)=plt.subplots(1,2,figsize=(13,4))
a1.plot(diurnal.index, diurnal.values*100, marker="o", color="#c0392b")
a1.set_title("Diurnal: share of time with an active alert somewhere (by hour, UTC)")
a1.set_xlabel("hour of day (UTC; Kyiv = UTC+3)"); a1.set_ylabel("% of bins with ≥1 oblast under alert"); a1.set_xticks(range(0,24,2))
labels=["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
a2.bar(labels, weekday.values*100, color="#2c3e50")
a2.set_title("Weekly: share of time with an active alert somewhere"); a2.set_ylabel("%")
fig.tight_layout(); fig.savefig(FIG/"03_seasonality.png", dpi=120)

# ---------- FIG 4: alert duration distribution (event-level, capped 24h) ----------
dur_min = (df.f-df.s).dt.total_seconds()/60
fig,ax=plt.subplots(figsize=(9,4))
ax.hist(dur_min.clip(upper=300), bins=60, color="#16a085")
ax.axvline(dur_min.median(), color="#c0392b", ls="--", label=f"median {dur_min.median():.0f} min")
ax.set_title("Air-raid alert duration distribution (event-level, x-axis capped at 300 min)")
ax.set_xlabel("alert duration (minutes)"); ax.set_ylabel("# alerts"); ax.legend()
fig.tight_layout(); fig.savefig(FIG/"04_duration_hist.png", dpi=120)

summary = {
  "rows_used": int(len(df)),
  "date_range": [str(df.s.min()), str(df.f.max())],
  "n_oblasts": len(obl),
  "median_duration_min": round(float(dur_min.median()),1),
  "mean_duration_min": round(float(dur_min.mean()),1),
  "peak_month": str(monthly.idxmax().date()),
  "peak_month_oblast_hours": round(float(monthly.max()),0),
  "top5_oblasts_by_hours": {k:round(float(v),0) for k,v in tot_hours.sort_values(ascending=False).head(5).items()},
  "busiest_hour_utc": int(diurnal.idxmax()),
  "quietest_hour_utc": int(diurnal.idxmin()),
}
json.dump(summary, open(ROOT/"data/processed/profile_summary.json","w"), indent=2, ensure_ascii=False)
print(json.dumps(summary, indent=2, ensure_ascii=False))
print("\nfigures written to figures/01..04")
# expose national daily series for the forecasting module
nat.rename("oblast_hours").to_csv(ROOT/"data/processed/national_daily_alert_hours.csv")
