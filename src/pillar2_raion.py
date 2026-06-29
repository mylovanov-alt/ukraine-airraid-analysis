#!/usr/bin/env python3
"""Pillar 2 at RAION level — the spatial decomposition of the 'constant grind'.

The 4-year burstiness TREND cannot be rerun at raion level: raion-level alerts
barely exist before mid-2025, so there is no 2022-24 district history. What we
CAN do (district era, Dec 2025+) is ask how constant vs bursty each district's
alerts are, by distance to the front — which explains the national smoothing:
the war's weight now sits on front districts that are under alert almost every day.
"""
import json
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import sys; sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_stats import ols
ROOT = Path(__file__).resolve().parent.parent

pan = pd.read_csv(ROOT/"data/processed/panel_raion_daily.csv", parse_dates=["date"])
geo = pd.read_csv(ROOT/"data/processed/raion_geo.csv"); geo["key"]=geo.adm2_en.str.lower().str.strip()
WIN = pd.Timestamp("2025-12-01", tz="UTC"); pan=pan[pan.date>=WIN]
dates = pd.date_range(pan.date.min(), pan.date.max(), freq="D")
M = pan.pivot_table(index="raion", columns="date", values="hours", aggfunc="sum").reindex(columns=dates).fillna(0.0)

rows=[]
for r in M.index:
    h=M.loc[r].values
    active=(h>0).mean()                       # share of days with any alert (1=every day)
    cv=h.std()/h.mean() if h.mean()>0 else np.nan
    rows.append({"raion":r,"key":r.replace(" raion","").lower().strip(),
                 "active_share":active,"cv":cv,"mean_hpd":h.mean()})
d=pd.DataFrame(rows).merge(geo[["key","front_dist_km","oblast_en"]],on="key",how="inner").dropna()

r_act=np.corrcoef(d.front_dist_km, d.active_share)[0,1]
r_cv =np.corrcoef(d.front_dist_km, d.cv)[0,1]
print(f"district era {dates.min().date()}..{dates.max().date()} ({len(dates)} days), {len(d)} raions")
print(f"corr(distance, share of days under alert) = {r_act:+.3f}   (front = constant)")
print(f"corr(distance, day-to-day burstiness CV)   = {r_cv:+.3f}   (rear = bursty)")
near=d[d.front_dist_km<100]; far=d[d.front_dist_km>300]
print(f"near front (<100km): under alert {near.active_share.mean()*100:.0f}% of days, CV {near.cv.mean():.2f}")
print(f"deep rear (>300km):  under alert {far.active_share.mean()*100:.0f}% of days, CV {far.cv.mean():.2f}")

# ---- TREND within the district era (the 4-year escalation is national: see fig 01) ----
daily = M.sum(axis=0)                     # total district-hours under alert per day
ti = np.arange(len(daily))
tr = ols(np.column_stack([np.ones(len(daily)), ti]), daily.values)
slope_per_month = tr["beta"][1]*30
print(f"\ndistrict-era trend: slope = {tr['beta'][1]:+.2f} district-hours/day per day "
      f"({slope_per_month:+.0f}/month), t={tr['t'][1]:.1f} -> {'rising' if tr['beta'][1]>0 else 'falling'}")
wk = daily.resample("7D").mean()
figT,axT=plt.subplots(figsize=(11,4))
axT.plot(daily.index, daily.values, color="#bbb", lw=.8, label="daily")
axT.plot(wk.index, wk.values, color="#c0392b", lw=2, label="weekly average")
axT.plot(daily.index, tr["beta"][0]+tr["beta"][1]*ti, color="#111", ls="--", lw=1.4, label="linear trend")
axT.set_title("Trend in total raion-level air-raid load (Dec 2025–Jun 2026)")
axT.set_ylabel("total raion-hours under alert / day"); axT.legend(); figT.autofmt_xdate()
figT.tight_layout(); figT.savefig(ROOT/"figures/15_raion_trend.png", dpi=120)

fig,(a1,a2)=plt.subplots(1,2,figsize=(13,5))
a1.scatter(d.front_dist_km, d.active_share*100, s=26, color="#c0392b", alpha=.7)
a1.set_xlabel("distance to front line (km)"); a1.set_ylabel("% of days with an alert")
a1.set_title("Near the front: under alert almost every day")
a2.scatter(d.front_dist_km, d.cv, s=26, color="#2c3e50", alpha=.7)
a2.set_xlabel("distance to front line (km)"); a2.set_ylabel("day-to-day burstiness (higher = spikier)")
a2.set_title("In the rear: rare, bursty spikes")
fig.suptitle("Why the national threat looks 'constant': it depends where you are (by raion, Dec 2025–Jun 2026)")
fig.tight_layout(); fig.savefig(ROOT/"figures/14_raion_burstiness.png", dpi=120)

json.dump({"window":[str(dates.min().date()),str(dates.max().date())],"n_raions":int(len(d)),
  "corr_dist_active":round(float(r_act),3),"corr_dist_cv":round(float(r_cv),3),
  "near_active_pct":round(float(near.active_share.mean()*100),0),"near_cv":round(float(near.cv.mean()),2),
  "far_active_pct":round(float(far.active_share.mean()*100),0),"far_cv":round(float(far.cv.mean()),2),
  "trend_slope_per_month":round(float(slope_per_month),1),"trend_t":round(float(tr['t'][1]),1),
  "trend_dir":("rising" if tr['beta'][1]>0 else "falling")},
  open(ROOT/"data/processed/pillar2_raion_summary.json","w"), indent=2)
print("figure 14 + pillar2_raion_summary.json written")
