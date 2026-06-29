#!/usr/bin/env python3
"""A stockpile / integrate-and-fire model of REAR salvos.

Structural idea: the adversary accumulates missiles & drones at rate r per day, then
fires a salvo into the rear. Two falsifiable predictions:
  H1 (accumulation): salvo SIZE grows with the GAP since the previous salvo.
  H2 (depletion):    the GAP to the NEXT salvo grows with the SIZE of this one.
Plus a characteristic refill period K = the typical gap between salvos.

CONFOUND: over the war salvos grew bigger AND more frequent (escalation), so big
salvos coincide with short gaps from the trend alone — which would mask/reverse a
real within-regime accumulation effect. We therefore test both predictions while
controlling for a smooth time trend (years + years^2). Permutation tests shuffle the
focal predictor, refitting the full model, to get the partial significance.
"""
import json
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import sys; sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_stats import ols
ROOT = Path(__file__).resolve().parent.parent; rng=np.random.default_rng(0)

ob = pd.read_csv(ROOT/"data/processed/panel_oblast_daily.csv", parse_dates=["date"])
fd = pd.read_csv(ROOT/"data/processed/pillar1_oblast_table.csv")[["oblast","front_dist_km"]]
rear = fd[fd.front_dist_km>300].oblast.tolist()
s = ob[ob.oblast.isin(rear)].groupby("date").hours.sum().sort_index().asfreq("D").fillna(0.0)
v=s.values; dts=s.index; n=len(v)
base=pd.Series(v).rolling(30,min_periods=10).median().values
mad =pd.Series(np.abs(v-base)).rolling(30,min_periods=10).median().values
z=(v-base)/(1.4826*mad+1e-6); excess=np.clip(v-base,0,None)
isb=(z>3)&(v>np.nanpercentile(v,60))

ep=[]; i=0
while i<n:
    if isb[i]:
        j=i
        while j+1<n and (isb[j+1] or (j+2<n and isb[j+2])): j+=1
        sl=slice(i,j+1); ep.append({"start":i,"peak":float(v[sl].max()),
            "integ":float(excess[sl].sum()),"date":dts[i]}); i=j+1
    else: i+=1
E=pd.DataFrame(ep)
E["gap_prev"]=E["start"].diff(); E["gap_next"]=E["gap_prev"].shift(-1)
E["tnum"]=(E.date-E.date.min()).dt.days/365.25
K=E.gap_prev.median()
print(f"deep-rear oblasts: {len(rear)} | salvos: {len(E)} | {dts[0].date()}..{dts[-1].date()}")
print(f"characteristic refill K = {K:.0f} d median ({E.gap_prev.mean():.0f} mean)")

def fit(df, ycol, xcol, controls=True):
    df=df.dropna(subset=[ycol,xcol]).copy()
    cols=[np.ones(len(df)), df[xcol].values]
    if controls: cols += [df.tnum.values, df.tnum.values**2]
    X=np.column_stack(cols); r=ols(X, df[ycol].values); b=r["beta"][1]; t=r["t"][1]
    # permutation: shuffle focal predictor, refit full model
    perm=0
    for _ in range(20000):
        Xp=X.copy(); Xp[:,1]=rng.permutation(Xp[:,1])
        if abs(ols(Xp, df[ycol].values)["beta"][1])>=abs(b): perm+=1
    return b, t, r["r2"], perm/20000, len(df)

print("\n          PREDICTION                         slope      t     R²   perm-p   n")
for label,yc,xc in [("H1 raw   size~gap (no control)","peak","gap_prev"),
                    ("H2 raw   nextgap~size (no control)","gap_next","peak")]:
    b,t,r2,p,nn=fit(E,yc,xc,controls=False)
    print(f"{label:34s} {b:8.3f} {t:6.2f} {r2:5.2f} {p:7.3f} {nn:4d}")
H1=fit(E,"peak","gap_prev",True); H2=fit(E,"gap_next","peak",True)
print(f"{'H1 trend-controlled size~gap':34s} {H1[0]:8.3f} {H1[1]:6.2f} {H1[2]:5.2f} {H1[3]:7.3f} {H1[4]:4d}")
print(f"{'H2 trend-controlled nextgap~size':34s} {H2[0]:8.3f} {H2[1]:6.2f} {H2[2]:5.2f} {H2[3]:7.3f} {H2[4]:4d}")

# figures
fig,ax=plt.subplots(figsize=(12,3.8)); ax.plot(dts,v,color="#34495e",lw=.7)
ax.scatter(E.date,[v[k] for k in E.start],color="#c0392b",s=22,zorder=3,label="detected salvo")
ax.set_title("Deep-rear air-raid load with detected salvos (oblasts >300 km from front)")
ax.set_ylabel("rear oblast-hours / day"); ax.legend(); fig.autofmt_xdate(); fig.tight_layout()
fig.savefig(ROOT/"figures/17_rear_salvos.png",dpi=120)

d1=E.dropna(subset=["gap_prev","peak"]); d2=E.dropna(subset=["gap_next","peak"])
fig,(a1,a2,a3)=plt.subplots(1,3,figsize=(14,4.2))
a1.scatter(d1.gap_prev,d1.peak,s=24,color="#c0392b"); a1.set_xlabel("days since previous salvo")
a1.set_ylabel("salvo peak (rear-hours)"); a1.set_title(f"H1 accumulation (trend-adj p={H1[3]:.2f})")
a2.scatter(d2.peak,d2.gap_next,s=24,color="#2c3e50"); a2.set_xlabel("salvo peak (rear-hours)")
a2.set_ylabel("days until next salvo"); a2.set_title(f"H2 depletion (trend-adj p={H2[3]:.2f})")
a3.hist(E.gap_prev.dropna(),bins=20,color="#16a085"); a3.axvline(K,color="#c0392b",ls="--")
a3.set_xlabel("gap between salvos (days)"); a3.set_title(f"Refill period K≈{K:.0f} d")
fig.tight_layout(); fig.savefig(ROOT/"figures/18_stockpile_model.png",dpi=120)

json.dump({"n_salvos":int(len(E)),"K_days":round(float(K),1),
  "H1_slope":round(float(H1[0]),3),"H1_t":round(float(H1[1]),2),"H1_perm_p":round(H1[3],4),
  "H2_slope":round(float(H2[0]),4),"H2_t":round(float(H2[1]),2),"H2_perm_p":round(H2[3],4),
  "supported": bool(H1[3]<0.05 and H1[0]>0 and H2[3]<0.05 and H2[0]>0)},
  open(ROOT/"data/processed/stockpile_summary.json","w"),indent=2)
print("\nfigures 17,18 + stockpile_summary.json written")
