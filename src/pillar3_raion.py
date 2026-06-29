#!/usr/bin/env python3
"""Pillar 3 (hazard) at RAION level, for the oblast-vs-raion comparison.
Predict next-day 'alert day' (>1h under alert) per raion from recent own history +
national load + distance to front. Recent raion-dense window. Out-of-sample AUC.
"""
import json
from pathlib import Path
import numpy as np, pandas as pd
import sys; sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_stats import logistic, predict_logit, auc, zscore
ROOT = Path(__file__).resolve().parent.parent

pan = pd.read_csv(ROOT/"data/processed/panel_raion_daily.csv", parse_dates=["date"])
geo = pd.read_csv(ROOT/"data/processed/raion_geo.csv"); geo["key"]=geo.adm2_en.str.lower().str.strip()
nat = pd.read_csv(ROOT/"data/processed/panel_national_daily.csv", parse_dates=["date"]).set_index("date").hours
WIN = pd.Timestamp("2025-12-01", tz="UTC")
pan = pan[pan.date>=WIN]
dates = pd.date_range(pan.date.min(), pan.date.max(), freq="D")
rai = pan.raion.unique()
# dense raion x day grid of hours
M = (pan.pivot_table(index="raion", columns="date", values="hours", aggfunc="sum")
        .reindex(index=rai, columns=dates).fillna(0.0))
rows=[]
fd = dict(zip((geo.adm2_en.str.lower().str.strip()), geo.front_dist_km))
for r in rai:
    key=r.replace(" raion","").lower().strip(); dist=fd.get(key, np.nan)
    h=M.loc[r].values
    for i in range(7, len(dates)-1):
        rows.append((r, dates[i], h[i], h[max(0,i-6):i+1].mean(),
                     float(nat.get(dates[i],0.0)), dist, 1.0 if h[i+1]>1 else 0.0))
d=pd.DataFrame(rows, columns=["raion","date","h_lag1","h_ma7","nat","front","y"]).dropna()
X=np.column_stack([np.ones(len(d)), zscore(np.log(d.h_lag1+1)), zscore(np.log(d.h_ma7+1)),
                   zscore(np.log(d.nat+1)), zscore(d.front)])
cut=d.date.quantile(0.8); tr=(d.date<cut).values; te=~tr
m=logistic(X[tr], d.y.values[tr]); p=predict_logit(m["beta"], X[te])
A=auc(d.y.values[te], p)
print(f"raion window {dates.min().date()}..{dates.max().date()}  rows={len(d)}  raions={len(rai)}")
print(f"raion next-day alert-day hazard  OOS AUC = {A:.3f}  (train<{cut.date()}, n_test={te.sum()})")
json.dump({"auc":round(float(A),3),"window":[str(dates.min().date()),str(dates.max().date())],
           "n_raions":int(len(rai)),"n_test":int(te.sum())},
          open(ROOT/"data/processed/pillar3_raion_summary.json","w"), indent=2)
