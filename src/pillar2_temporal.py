#!/usr/bin/env python3
"""Pillar 2 — Temporal structure.

Tests: (a) winter elevation after removing the secular trend; (b) the diurnal
modal hour using a non-saturated onset metric, and whether night-concentration
shifted over the war; (c) "pulsation/concentration": does the daily series become
burstier over time (rolling coefficient of variation, Gini, lag-1 autocorrelation)?
"""
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import sys; sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_stats import ols

ROOT = Path(__file__).resolve().parent.parent
nat = pd.read_csv(ROOT/"data/processed/panel_national_daily.csv", parse_dates=["date"]).set_index("date")
nat = nat[:-1]  # drop partial last day
y = np.log(nat.hours.values + 1)
t = np.arange(len(nat))/365.25
month = nat.index.month.values

# ---- (a) winter effect after detrend (month dummies, baseline = July) ----
M = np.zeros((len(nat),12))
for i,m in enumerate(month): M[i,m-1]=1
X = np.column_stack([np.ones(len(nat)), t, t**2, np.delete(M,6,axis=1)])  # drop July col
res = ols(X, y)
names = ["int","t","t2"]+[f"m{m}" for m in range(1,13) if m!=7]
coef = dict(zip(names,res["beta"]))
def pct(m): return 0.0 if m==7 else (np.exp(coef[f"m{m}"])-1)*100
print("Winter elevation vs July (detrended, % higher in alert-hours):")
for m,lab in [(12,"Dec"),(1,"Jan"),(2,"Feb"),(11,"Nov"),(6,"Jun"),(8,"Aug")]:
    print(f"  {lab}: {pct(m):+5.0f}%")

# ---- (b) diurnal onsets ----
df = pd.read_csv(ROOT/"data/canonical/official_data_en.csv")
df["s"]=pd.to_datetime(df["started_at"],utc=True)
df["hour"]=df.s.dt.hour
early = df[df.s.dt.year<=2023]; late = df[df.s.dt.year>=2025]
de = early.hour.value_counts(normalize=True).sort_index()
dl = late.hour.value_counts(normalize=True).sort_index()
peak_utc = int(dl.idxmax())
print(f"\nDiurnal onset peak hour (2025-26): {peak_utc:02d}:00 UTC  (~{(peak_utc+3)%24:02d}:00 Kyiv summer)")
night = lambda d: d[(d.index>=19)|(d.index<3)].sum()*100
print(f"night share of onsets (19-03 UTC): early war {night(de):.0f}%  ->  late war {night(dl):.0f}%")

# ---- (c) burstiness over time ----
s = nat.hours
roll = 60
cv  = s.rolling(roll).std()/s.rolling(roll).mean()
gini = s.rolling(roll).apply(lambda x: (np.abs(np.subtract.outer(x,x)).mean())/(2*x.mean()) if x.mean()>0 else np.nan, raw=True)
ac1 = s.rolling(roll).apply(lambda x: pd.Series(x).autocorr(1), raw=False)
# trend test on rolling CV
valid = cv.dropna()
tt = np.arange(len(valid))
b = ols(np.column_stack([np.ones(len(valid)), tt]), valid.values)
print(f"\nrolling-CV trend slope (per day): {b['beta'][1]:+.2e}  t={b['t'][1]:.1f}  -> {'rising' if b['beta'][1]>0 else 'falling'} burstiness")

# ---- figures ----
fig,(a1,a2)=plt.subplots(1,2,figsize=(13,4.5))
a1.plot(de.index, de.values*100, marker="o", label="2022-23", color="#3498db")
a1.plot(dl.index, dl.values*100, marker="o", label="2025-26", color="#c0392b")
a1.axvspan(19,24,color="#eee"); a1.axvspan(0,3,color="#eee")
a1.set_title("Diurnal onset distribution (share of alert starts by hour)")
a1.set_xlabel("hour UTC (Kyiv≈+3); shaded = night"); a1.set_ylabel("% of onsets"); a1.legend()
mm=[pct(m) for m in range(1,13)]
a2.bar(range(1,13), mm, color=["#c0392b" if m in (12,1,2) else "#2c3e50" for m in range(1,13)])
a2.axhline(0,color="k",lw=.7); a2.set_xticks(range(1,13))
a2.set_title("Detrended monthly effect vs July (red = winter)"); a2.set_ylabel("% higher alert-hours")
fig.tight_layout(); fig.savefig(ROOT/"figures/08_seasonality.png", dpi=120)

fig,ax=plt.subplots(figsize=(12,4))
ax.plot(cv.index, cv.values, color="#8e44ad", label="rolling 60-day CV")
ax.plot(gini.index, gini.values, color="#e67e22", label="rolling 60-day Gini")
ax.plot(ac1.index, ac1.values, color="#16a085", alpha=.7, label="rolling lag-1 autocorr")
ax.set_title("Burstiness / concentration of daily alert load over time")
ax.set_ylabel("dispersion measure"); ax.legend()
fig.tight_layout(); fig.savefig(ROOT/"figures/09_burstiness.png", dpi=120)
print("\nfigures 08, 09 written")
