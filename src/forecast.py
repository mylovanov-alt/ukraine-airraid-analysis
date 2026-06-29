#!/usr/bin/env python3
"""Forecasting stretch goal: short-horizon (14-day) forecast of national daily
air-raid load (oblast-hours under alert).

Honest premise: alerts are driven by exogenous military decisions, and the
weekday profile is flat, so strong seasonal structure is absent. The point of
this module is to (a) establish how hard the series is to predict and (b) test
whether anything beats a naive baseline — a negative result is still a result.
"""
import json
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
y = pd.read_csv(ROOT/"data/processed/national_daily_alert_hours.csv",
                index_col=0, parse_dates=True).iloc[:,0].asfreq("D").fillna(0)
y = y[:-1]  # drop possibly-partial last day

H = 14
train, test = y[:-H], y[-H:]

def mae(a,b): return float(np.mean(np.abs(a-b)))
def rmse(a,b): return float(np.sqrt(np.mean((a-b)**2)))
def mape(a,b): return float(np.mean(np.abs((a-b)/np.where(b==0,np.nan,b)))*100)

preds = {}
preds["naive (last value)"]      = np.repeat(train.iloc[-1], H)
preds["seasonal-naive (7d)"]     = train.iloc[-7:].values[ (np.arange(H))%7 ]
preds["moving avg (28d)"]        = np.repeat(train.iloc[-28:].mean(), H)
# Holt-Winters (weekly) if available
try:
    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    m = ExponentialSmoothing(train, trend="add", seasonal="add", seasonal_periods=7,
                             initialization_method="estimated").fit()
    preds["Holt-Winters (add,7)"] = m.forecast(H).values
except Exception as e:
    print("statsmodels HW unavailable:", e)

rows=[]
for name,p in preds.items():
    p=np.asarray(p,dtype=float)
    rows.append({"model":name,"MAE":round(mae(p,test.values),1),
                 "RMSE":round(rmse(p,test.values),1),"MAPE%":round(mape(p,test.values),1)})
res=pd.DataFrame(rows).sort_values("MAE")
print("14-day holdout backtest (national oblast-hours/day):\n")
print(res.to_string(index=False))
best=res.iloc[0]["model"]
print(f"\nbest by MAE: {best}")
print(f"baseline seasonal-naive MAE: {res.set_index('model').loc['seasonal-naive (7d)','MAE']}")

# ---------- figure ----------
fig,ax=plt.subplots(figsize=(12,4.5))
hist=y[-120:]
ax.plot(hist.index, hist.values, color="#34495e", lw=1.2, label="actual (last 120d)")
ax.axvspan(test.index[0], test.index[-1], color="#f4d03f", alpha=.25, label="14-day holdout")
for name,p in preds.items():
    ax.plot(test.index, p, marker=".", lw=1.2, label=f"{name}")
ax.set_title("14-day forecast backtest — national air-raid load (oblast-hours/day)")
ax.set_ylabel("oblast-hours under alert / day"); ax.legend(fontsize=8, ncol=2)
fig.autofmt_xdate(); fig.tight_layout(); fig.savefig(ROOT/"figures/05_forecast_backtest.png", dpi=120)

json.dump({"horizon_days":H,"backtest":rows,"best_model":best,
           "interpretation":"low skill vs naive baselines expected — exogenously driven series"},
          open(ROOT/"data/processed/forecast_summary.json","w"), indent=2)
print("\nfigures/05_forecast_backtest.png written")
