#!/usr/bin/env python3
"""Pillar 1 at RAION level — standalone (raion is the unit; no oblast grouping).

Mirrors the oblast danger analysis: regress raion alert burden on the raion
covariates we actually have — distance to front and raion area (a size control;
raion population is not in the dataset). Real raion centroids from raion_geo.csv.
Also computes a within-oblast gradient for the separate comparison report.
"""
import json
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import sys; sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_stats import ols, zscore
ROOT = Path(__file__).resolve().parent.parent
rng = np.random.default_rng(0)

geo = pd.read_csv(ROOT/"data/processed/raion_geo.csv"); geo["key"]=geo.adm2_en.str.lower().str.strip()
pan = pd.read_csv(ROOT/"data/processed/panel_raion_daily.csv", parse_dates=["date"])
# District-level alerting only becomes the norm in late 2025 (≈0 raion alerts before
# 2025; oblast-level collapses by 2025Q4). Restrict to the district-level era so the
# per-district burden is real, not a 4-year dilution.
WIN = pd.Timestamp("2025-12-01", tz="UTC"); pan = pan[pan.date>=WIN]
ndays=(pan.date.max()-pan.date.min()).days+1
b = pan.groupby("raion").agg(total_hours=("hours","sum")).reset_index()
b["mean_hpd"]=b.total_hours/ndays
b["key"]=b.raion.str.replace(" raion","",case=False).str.lower().str.strip()
d=b.merge(geo[["key","oblast_en","front_dist_km","area_sqkm"]],on="key",how="inner")
print(f"window {pan.date.min().date()}..{pan.date.max().date()} ({ndays} d) | matched raions: {len(d)}")

y=zscore(np.log(d.mean_hpd.values+0.01))
def perm_p(Z,col,obs,B=20000):
    return sum(abs(ols(Z, zscore(rng.permutation(np.log(d.mean_hpd.values+0.01))))["beta"][col])>=abs(obs) for _ in range(B))/B
# standalone two-predictor regression
Z=np.column_stack([np.ones(len(d)), zscore(d.front_dist_km.values), zscore(np.log(d.area_sqkm.values))])
r=ols(Z,y)
pf=perm_p(Z,1,r["beta"][1]); pa=perm_p(Z,2,r["beta"][2])
print("\nStandalone raion regression (outcome: z log mean hours/day):")
print(f"  front_dist_km  beta={r['beta'][1]:+.3f}  perm-p={pf:.4f}")
print(f"  log area       beta={r['beta'][2]:+.3f}  perm-p={pa:.4f}")
print(f"  R^2 = {r['r2']:.3f}")
# within-oblast (for the comparison report only)
obl=pd.get_dummies(d.oblast_en,drop_first=True).values.astype(float)
rf=ols(np.column_stack([np.ones(len(d)),zscore(d.front_dist_km.values),obl]), y)
print(f"  within-oblast front beta={rf['beta'][1]:+.3f} (oblast fixed effects)")

top=d.sort_values("mean_hpd",ascending=False).head(12)
print("\nMost dangerous raions:\n", top[["raion","oblast_en","front_dist_km","mean_hpd"]].round(2).to_string(index=False))

# ---- FIG 11: burden vs front distance, single colour + binned-median trend ----
fig,ax=plt.subplots(figsize=(10,6))
ax.scatter(d.front_dist_km, d.mean_hpd, s=26, color="#c0392b", alpha=.7, edgecolor="#7d2018", linewidth=.3)
bins=np.arange(0,820,80); cen=(bins[:-1]+bins[1:])/2
med=[np.median(d.mean_hpd[(d.front_dist_km>=bins[i])&(d.front_dist_km<bins[i+1])]) if ((d.front_dist_km>=bins[i])&(d.front_dist_km<bins[i+1])).sum() else np.nan for i in range(len(bins)-1)]
ax.plot(cen, med, color="#111", lw=2, marker="o", label="median burden per 80 km band")
ax.set_xlabel("distance to front line (km)"); ax.set_ylabel("mean hours under alert / day")
ax.set_title(f"Raion danger falls with distance to the front ({len(d)} raions)"); ax.legend()
fig.tight_layout(); fig.savefig(ROOT/"figures/11_raion_danger.png", dpi=120)

# ---- FIG 13: geography — most-alerted raions ----
fig,ax=plt.subplots(figsize=(9,7))
t=d.sort_values("mean_hpd",ascending=True).tail(18)
ax.barh([f"{r.raion} ({r.front_dist_km:.0f} km)" for r in t.itertuples()], t.mean_hpd, color="#2c3e50")
ax.set_xlabel("mean hours under alert / day"); ax.set_title("Most-alerted raions (distance to front in brackets)")
fig.tight_layout(); fig.savefig(ROOT/"figures/13_raion_geography.png", dpi=120)

# ---- FIG 12: within-oblast (kept for comparison report) ----
fig,axs=plt.subplots(1,3,figsize=(13,4.2),sharey=True)
for ax,ob in zip(axs,["Dnipropetrovska","Kharkivska","Khersonska"]):
    s=d[d.oblast_en==ob]; ax.scatter(s.front_dist_km,s.mean_hpd,s=30,color="#c0392b")
    ax.set_title(ob); ax.set_xlabel("km to front")
axs[0].set_ylabel("mean hours/day"); fig.suptitle("Within a single oblast, raions closer to the front alert more")
fig.tight_layout(); fig.savefig(ROOT/"figures/12_raion_within_oblast.png", dpi=120)

json.dump({"window":[str(pan.date.min().date()),str(pan.date.max().date())],"n_raions":int(len(d)),
  "front_beta":round(float(r['beta'][1]),3),"front_perm_p":round(pf,4),
  "area_beta":round(float(r['beta'][2]),3),"area_perm_p":round(pa,4),"r2":round(float(r['r2']),3),
  "within_oblast_beta":round(float(rf['beta'][1]),3),
  "top":{f"{x.raion}": round(float(x.mean_hpd),2) for x in top.head(8).itertuples()}},
  open(ROOT/"data/processed/pillar1_raion_summary.json","w"), indent=2, ensure_ascii=False)
print("\nfigures 11,12,13 + pillar1_raion_summary.json written")
