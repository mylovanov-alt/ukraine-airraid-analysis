#!/usr/bin/env python3
"""Statistical significance tests for the headline claims — done properly, with
tests that respect autocorrelation and small n.

A. Pillar 3 national forecast: Diebold-Mariano test (Newey-West HAC) for equal
   predictive accuracy, model vs the toughest baseline (MA7) and vs seasonal-naive,
   at 1- and 7-day horizons. Plus block-bootstrap CI on skill.
B. Pillar 3 per-oblast hazard: cluster bootstrap (resample dates) CI for AUC,
   pooled and rear-only; test vs 0.5.
C. Pillar 1 drivers: permutation test (shuffle burden across oblasts) for the
   front-distance, density and population coefficients — valid at n=24.
D. Pillar 2 burstiness: NON-overlapping quarterly test (the earlier t=-59 on a
   rolling window was invalid); Spearman trend with permutation p.
"""
import json, math
from pathlib import Path
import numpy as np, pandas as pd
import sys; sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_stats import ols, logistic, predict_logit, auc, zscore

ROOT = Path(__file__).resolve().parent.parent
def Phi(z): return 0.5*(1+math.erf(z/math.sqrt(2)))
def p_two(z): return 2*(1-Phi(abs(z)))
rng = np.random.default_rng(0)
S = {"forecast":{}, "hazard":{}, "drivers":{}, "burstiness":{}}  # -> stats_summary.json

# ============ A. national forecast DM tests ============
nat = pd.read_csv(ROOT/"data/processed/panel_national_daily.csv", parse_dates=["date"]).set_index("date")[:-1]
h = nat.hours.values.astype(float); n=len(h); logh=np.log(h+1)
doy = nat.index.dayofyear.values; t=np.arange(n)/365.25
def feat(i):
    return [1.0, logh[i], logh[i-1], logh[i-2], logh[i-6], logh[i-13],
            logh[i-6:i+1].mean(), logh[i-27:i+1].mean(),
            np.sin(2*np.pi*doy[i]/365.25), np.cos(2*np.pi*doy[i]/365.25), t[i]]
def oos(horizon, test_days=200):
    X=[]; idx=[]
    for i in range(30, n-horizon): X.append(feat(i)); idx.append(i)
    X=np.array(X); idx=np.array(idx); start=n-test_days-horizon
    e_m=[]; e_ma=[]; e_sn=[]
    for j in np.where(idx>=start)[0]:
        if j<60: continue
        b=ols(X[:j], np.array([logh[idx[k]+horizon] for k in range(j)]))["beta"]
        i=idx[j]; a=h[i+horizon]
        e_m.append(abs((np.exp(X[j]@b)-1)-a))
        e_ma.append(abs(h[i-6:i+1].mean()-a))
        e_sn.append(abs(h[i+horizon-7]-a) if i+horizon-7>=0 else abs(h[i]-a))
    return np.array(e_m), np.array(e_ma), np.array(e_sn)
def dm(e1, e2, L):
    d=e1-e2; n=len(d); dbar=d.mean()
    g0=np.mean((d-dbar)**2); s=g0
    for l in range(1,L+1):
        c=np.mean((d[l:]-dbar)*(d[:-l]-dbar)); s+=2*(1-l/(L+1))*c
    var=s/n; stat=dbar/math.sqrt(var); return stat, p_two(stat)
def block_skill_ci(e_m, e_base, block=14, B=2000):
    n=len(e_m); sk=[]
    nb=int(np.ceil(n/block))
    for _ in range(B):
        starts=rng.integers(0,n,nb); idx=np.concatenate([np.arange(s,s+block) for s in starts])%n
        idx=idx[:n]; sk.append(1-e_m[idx].mean()/e_base[idx].mean())
    return np.percentile(sk,[2.5,97.5])

print("=== A. National forecast — Diebold-Mariano (negative stat = model better) ===")
for hz,L in [(1,1),(7,7)]:
    em,ema,esn=oos(hz,200)
    s1,p1=dm(em,ema,L); s2,p2=dm(em,esn,L)
    ci=block_skill_ci(em,ema)
    print(f"{hz}-day (n={len(em)}): vs MA7   DM={s1:+.2f} p={p1:.3f} | skill%CI={ci[0]*100:+.0f}..{ci[1]*100:+.0f}")
    print(f"{hz}-day        : vs seas-naive DM={s2:+.2f} p={p2:.4f}")
    S["forecast"][f"{hz}d"]={"dm_vs_ma7":round(float(s1),2),"p_vs_ma7":round(float(p1),4),
        "dm_vs_snaive":round(float(s2),2),"p_vs_snaive":round(float(p2),4),
        "mae_model":round(float(em.mean()),1),"mae_ma7":round(float(ema.mean()),1),
        "mae_snaive":round(float(esn.mean()),1),
        "skill_ci_pct":[round(float(ci[0]*100),0),round(float(ci[1]*100),0)]}

# ============ B. per-oblast AUC bootstrap ============
ob=pd.read_csv(ROOT/"data/processed/panel_oblast_daily.csv", parse_dates=["date"])
fd=pd.read_csv(ROOT/"data/processed/pillar1_oblast_table.csv")[["oblast","front_dist_km"]]
ob=ob.merge(fd,on="oblast").dropna(subset=["front_dist_km"]).sort_values(["oblast","date"])
g=ob.groupby("oblast")
ob["h_lag1"]=g.hours.shift(1); ob["h_ma7"]=g.hours.shift(1).rolling(7).mean().reset_index(0,drop=True)
ob["target"]=(g.hours.shift(-1)>3).astype(float)
natmap=nat.hours; ob["nat_today"]=ob.date.map(natmap); ob["doy"]=ob.date.dt.dayofyear
d=ob.dropna(subset=["h_lag1","h_ma7","target","nat_today"]).copy()
feats=["h_lag1","h_ma7","nat_today","front_dist_km"]
Xb=np.column_stack([np.ones(len(d))]+[zscore(np.log(d[f].values+1) if f!='front_dist_km' else d[f].values) for f in feats]
                   +[np.sin(2*np.pi*d.doy/365.25),np.cos(2*np.pi*d.doy/365.25)])
cut=d.date.quantile(0.8); tr=(d.date<cut).values; te=~tr
mb=logistic(Xb[tr], d.target.values[tr]); p=predict_logit(mb["beta"],Xb[te])
dte=d[te].copy(); dte["p"]=p
def boot_auc(df, B=300, rear=False):
    sub=df[df.front_dist_km>300] if rear else df
    dates=sub.date.unique()
    groups={x:sub[sub.date==x][["target","p"]].values for x in dates}
    out=[]
    for _ in range(B):
        sd=rng.choice(dates,len(dates),replace=True)
        arr=np.vstack([groups[x] for x in sd])
        out.append(auc(arr[:,0],arr[:,1]))
    return np.nanpercentile(out,[2.5,97.5])
print("\n=== B. Per-oblast hazard AUC (cluster bootstrap by date) ===")
pooled=float(auc(dte.target.values,dte.p.values)); pooled_ci=boot_auc(dte)
rear=dte[dte.front_dist_km>300]
rear_auc=float(auc(rear.target.values,rear.p.values)); rear_ci=boot_auc(dte,rear=True)
print(f"pooled AUC {pooled:.3f}  95%CI {pooled_ci}")
print(f"rear   AUC {rear_auc:.3f}  95%CI {rear_ci}  (H0 AUC=0.5)")
S["hazard"]={"pooled_auc":round(pooled,3),"pooled_ci":[round(float(pooled_ci[0]),3),round(float(pooled_ci[1]),3)],
    "rear_auc":round(rear_auc,3),"rear_ci":[round(float(rear_ci[0]),3),round(float(rear_ci[1]),3)]}

# ============ C. Pillar 1 permutation ============
p1=pd.read_csv(ROOT/"data/processed/pillar1_oblast_table.csv")
y=zscore(np.log(p1.hours_per_day.values)); preds=["front_dist_km","industrial","pop_k","density"]
Z=np.column_stack([np.ones(len(p1))]+[zscore(p1[c].values) for c in preds])
obs=ols(Z,y)["beta"]
B=20000; cnt=np.zeros(len(obs))
for _ in range(B):
    yp=rng.permutation(y); bb=ols(Z,yp)["beta"]; cnt+=(np.abs(bb)>=np.abs(obs)).astype(int)
pp=cnt/B
print("\n=== C. Pillar 1 driver permutation test (n=24, 20k perms) ===")
for nm,b,pv in zip(["intercept"]+preds,obs,pp):
    if nm=="intercept": continue
    print(f"  {nm:14s} beta={b:+.3f}  perm-p={pv:.4f}")
    S["drivers"][nm]={"beta":round(float(b),3),"perm_p":round(float(pv),4)}

# ============ D. Pillar 2 burstiness non-overlapping ============
s=nat.hours.copy(); q=s.resample("QS").apply(lambda x: x.std()/x.mean() if x.mean()>0 else np.nan).dropna()
qi=np.arange(len(q))
# Spearman via ranks
def spearman(a,b):
    ra=pd.Series(a).rank().values; rb=pd.Series(b).rank().values
    return np.corrcoef(ra,rb)[0,1]
rho=spearman(qi,q.values)
cntp=sum(abs(spearman(qi,rng.permutation(q.values)))>=abs(rho) for _ in range(20000))
print("\n=== D. Pillar 2 burstiness trend (non-overlapping quarterly CV, n=%d) ==="%len(q))
print(f"  Spearman rho={rho:+.3f}  perm-p={cntp/20000:.4f}  (negative = burstiness falling)")
S["burstiness"]={"spearman_rho":round(float(rho),3),"perm_p":round(float(cntp/20000),4),"n_quarters":int(len(q)),
    "cv_first":round(float(q.iloc[:4].mean()),2),"cv_last":round(float(q.iloc[-4:].mean()),2)}

json.dump(S, open(ROOT/"data/processed/stats_summary.json","w"), indent=2)
print("\nstats_summary.json written")
