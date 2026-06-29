#!/usr/bin/env python3
"""Research question: we can't predict tomorrow's burst — but can we at least
predict that a burst will happen WITHIN the next N days?

A 'burst' = a national alert-load day high relative to the recent regime (above the
trailing-60-day q-th percentile). We sweep three rarities:
  q80  ~ heavy day        (top 20%)
  q90  ~ strong spike     (top 10%)
  q95  ~ rare mass attack (top  5%, the genuine "surprise")
For each horizon N: given today, will there be >=1 burst in days t+1..t+N?
Logistic on recent load + season + recency, temporal 80/20 split, out-of-sample AUC.
If the week were predictable, AUC would rise with N. It does not.
"""
import json
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import sys; sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_stats import logistic, predict_logit, auc

ROOT = Path(__file__).resolve().parent.parent
nat = pd.read_csv(ROOT/"data/processed/panel_national_daily.csv", parse_dates=["date"]).set_index("date")[:-1]
h = nat.hours.values.astype(float); n=len(h); logh=np.log(h+1); doy=nat.index.dayofyear.values
HOR=[1,2,3,5,7,10,14]

def run(q):
    thr=pd.Series(h).rolling(60,min_periods=30).quantile(q).values
    burst=(h>thr).astype(float); burst[:30]=np.nan
    dsl=np.full(n,np.nan); last=-9999
    for i in range(n):
        dsl[i]=i-last
        if burst[i]==1: last=i
    def f(i): return [1.0,logh[i],logh[i-6:i+1].mean(),logh[i-27:i+1].mean(),
                       np.nan_to_num(burst[i-13:i+1].sum()),min(dsl[i],60)/60.0,
                       np.sin(2*np.pi*doy[i]/365.25),np.cos(2*np.pi*doy[i]/365.25),i/365.25]
    aucs={}; bases={}
    for N in HOR:
        X=[];y=[]
        for i in range(40,n-N):
            fut=burst[i+1:i+1+N]
            if np.isnan(fut).any(): continue
            X.append(f(i)); y.append(1.0 if fut.sum()>=1 else 0.0)
        X=np.array(X);y=np.array(y);cut=int(len(X)*0.8)
        m=logistic(X[:cut],y[:cut]);p=predict_logit(m["beta"],X[cut:])
        aucs[N]=round(float(auc(y[cut:],p)),3); bases[N]=round(float(y[cut:].mean()),2)
    return aucs,bases

labels={0.80:"heavy day (top 20%)",0.90:"strong spike (top 10%)",0.95:"rare mass attack (top 5%)"}
out={}
print(f"{'definition':<26}"+ "".join(f"{N}d".rjust(7) for N in HOR))
fig,ax=plt.subplots(figsize=(9,5))
for q,col in zip([0.80,0.90,0.95],["#95a5a6","#e67e22","#c0392b"]):
    a,b=run(q); out[f"q{int(q*100)}"]={"auc":a,"base":b}
    print(f"{labels[q]:<26}"+"".join(f"{a[N]:.2f}".rjust(7) for N in HOR))
    ax.plot(HOR,[a[N] for N in HOR],marker="o",color=col,label=labels[q])
ax.axhline(0.5,color="#333",ls=":",label="coin flip (no skill)")
ax.set_xlabel("warning horizon (days ahead)"); ax.set_ylabel("prediction quality (AUC)")
ax.set_ylim(0.4,0.8); ax.legend()
ax.set_title("Can we predict a burst within the next N days?  (out-of-sample)")
fig.tight_layout(); fig.savefig(ROOT/"figures/16_burst_horizon.png", dpi=120)
json.dump(out, open(ROOT/"data/processed/burst_horizon_summary.json","w"), indent=2)
print("\nfigure 16 + burst_horizon_summary.json written")
