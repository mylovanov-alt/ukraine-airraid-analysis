#!/usr/bin/env python3
"""Pillar 3 — Prediction as a non-stationary self-exciting hazard.

(A) NATIONAL INTENSITY. Predict next-day and next-week national alert load
    (oblast-hours/day) with a log-linear self-exciting model: trend + annual/weekly
    seasonality + lagged load (self-excitation). Validated by EXPANDING-WINDOW
    out-of-sample backtest against naive, seasonal-naive(7) and MA7 baselines.
    The self-excitation term is the Hawkes-style "an attack today raises tomorrow's
    hazard"; Pillar 2 showed this persistence rose over the war, so we expect skill
    where the earlier whole-period ARIMA had none.

(B) PER-OBLAST HAZARD. Predict whether each oblast has a heavy alert day tomorrow
    (>3h under alert) with logistic regression on own recent history + national
    load + front-distance + season. Out-of-sample AUC, pooled and by oblast.
"""
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import sys; sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_stats import ols, logistic, predict_logit, auc, zscore

ROOT = Path(__file__).resolve().parent.parent
nat = pd.read_csv(ROOT/"data/processed/panel_national_daily.csv", parse_dates=["date"]).set_index("date")[:-1]
h = nat.hours.values.astype(float)
n = len(h); logh = np.log(h+1)
doy = nat.index.dayofyear.values; dow = nat.index.dayofweek.values
t = np.arange(n)/365.25

def feat(i):
    """features available at day i to predict day i+k"""
    return [1.0, logh[i], logh[i-1], logh[i-2], logh[i-6], logh[i-13],
            logh[i-6:i+1].mean(), logh[i-27:i+1].mean(),
            np.sin(2*np.pi*doy[i]/365.25), np.cos(2*np.pi*doy[i]/365.25),
            t[i]]

def mae(a,b): return float(np.mean(np.abs(np.asarray(a)-np.asarray(b))))

def backtest(horizon, test_days=200):
    start = max(40, n - test_days - horizon)
    rows_X=[]; ys=[]; idxs=[]
    for i in range(30, n-horizon):
        rows_X.append(feat(i)); ys.append(logh[i+horizon]); idxs.append(i)
    X=np.array(rows_X); Y=np.array(ys); idxs=np.array(idxs)
    test_mask = idxs >= start
    pred_model=[]; pred_naive=[]; pred_snaive=[]; pred_ma=[]; actual=[]
    for j in np.where(test_mask)[0]:
        tr = np.arange(j)               # expanding window: all earlier samples
        if len(tr)<60: continue
        b = ols(X[tr], Y[tr])["beta"]
        i = idxs[j]
        pred_model.append(np.exp(X[j]@b)-1)
        pred_naive.append(h[i])               # last value
        pred_snaive.append(h[i-6+ (horizon-1)%7] if i-6>=0 else h[i])  # ~value one week before target
        pred_ma.append(h[i-6:i+1].mean())
        actual.append(h[i+horizon])
    actual=np.array(actual)
    out={"model":mae(pred_model,actual),"naive":mae(pred_naive,actual),
         "seasonal_naive":mae(pred_snaive,actual),"ma7":mae(pred_ma,actual),
         "n_test":len(actual)}
    return out, (idxs[test_mask][:len(actual)], actual, np.array(pred_model), np.array(pred_snaive))

print("=== (A) National intensity — expanding-window OOS MAE (oblast-hours/day) ===")
res1,bt1 = backtest(1); res7,bt7 = backtest(7)
for hz,r in [("1-day",res1),("7-day",res7)]:
    skill=(1-r["model"]/r["seasonal_naive"])*100
    print(f"{hz}: model {r['model']:.1f} | naive {r['naive']:.1f} | seasonal-naive {r['seasonal_naive']:.1f} | MA7 {r['ma7']:.1f}"
          f"  -> skill vs seasonal-naive: {skill:+.0f}%  (n={r['n_test']})")

# ---- (B) per-oblast next-day heavy-alert hazard ----
ob = pd.read_csv(ROOT/"data/processed/panel_oblast_daily.csv", parse_dates=["date"])
# front distance from pillar1 table
fd = pd.read_csv(ROOT/"data/processed/pillar1_oblast_table.csv")[["oblast","front_dist_km"]]
ob = ob.merge(fd, on="oblast", how="left").dropna(subset=["front_dist_km"])
ob = ob.sort_values(["oblast","date"])
g = ob.groupby("oblast")
ob["h_lag1"]=g.hours.shift(1); ob["h_ma7"]=g.hours.shift(1).rolling(7).mean().reset_index(0,drop=True)
ob["target"]=(g.hours.shift(-1)>3).astype(float)           # heavy alert tomorrow (>3h)
natmap=nat.hours; ob["nat_today"]=ob.date.map(natmap)
ob["doy"]=ob.date.dt.dayofyear
d=ob.dropna(subset=["h_lag1","h_ma7","target","nat_today"]).copy()
feats=["h_lag1","h_ma7","nat_today","front_dist_km"]
Xb=np.column_stack([np.ones(len(d))]+[zscore(np.log(d[f].values+1) if f!='front_dist_km' else d[f].values) for f in feats]
                   +[np.sin(2*np.pi*d.doy/365.25), np.cos(2*np.pi*d.doy/365.25)])
cut=d.date.quantile(0.8)
tr=(d.date<cut).values; te=~tr
mb=logistic(Xb[tr], d.target.values[tr])
p=predict_logit(mb["beta"], Xb[te])
A=auc(d.target.values[te], p)
print(f"\n=== (B) Per-oblast next-day heavy-alert hazard (>3h) ===")
print(f"pooled OOS AUC: {A:.3f}  (train<{cut.date()}, n_test={te.sum()})")
rear=d[te & (d.front_dist_km>300)]
if len(rear)>50:
    pr=predict_logit(mb["beta"], Xb[te][ (d.front_dist_km.values[te]>300) ])
    print(f"rear oblasts (>300km) OOS AUC: {auc(rear.target.values, pr):.3f}  (the meaningful, non-saturated test)")

# ---- figure: 7-day backtest ----
idx,act,pm,ps = bt7
dts=nat.index[idx]
fig,ax=plt.subplots(figsize=(12,4.5))
ax.plot(dts, act, color="#2c3e50", lw=1.4, label="actual")
ax.plot(dts, pm, color="#c0392b", lw=1.2, label="self-exciting model (7-day ahead)")
ax.plot(dts, ps, color="#999", lw=1.0, ls="--", label="seasonal-naive baseline")
ax.set_title("Pillar 3 — 7-day-ahead national alert-load forecast, out-of-sample")
ax.set_ylabel("oblast-hours under alert / day"); ax.legend(); fig.autofmt_xdate(); fig.tight_layout()
fig.savefig(ROOT/"figures/10_forecast_oos.png", dpi=120)
print("\nfigure 10 written")
