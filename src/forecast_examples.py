#!/usr/bin/env python3
"""Extract a few REAL example forecasts from the Pillar-3 model for the public
report, plus human-readable reference levels. Writes forecast_examples.json.
"""
import json
from pathlib import Path
import numpy as np, pandas as pd
import sys; sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_stats import ols

ROOT = Path(__file__).resolve().parent.parent
nat = pd.read_csv(ROOT/"data/processed/panel_national_daily.csv", parse_dates=["date"]).set_index("date")[:-2]
h = nat.hours.values.astype(float); n=len(h); logh=np.log(h+1)
doy = nat.index.dayofyear.values; t=np.arange(n)/365.25
def feat(i):
    return [1.0, logh[i], logh[i-1], logh[i-2], logh[i-6], logh[i-13],
            logh[i-6:i+1].mean(), logh[i-27:i+1].mean(),
            np.sin(2*np.pi*doy[i]/365.25), np.cos(2*np.pi*doy[i]/365.25), t[i]]

# expanding-window 1-day OOS predictions over the last 200 days
rows=[(i,feat(i)) for i in range(30,n-1)]
idx=np.array([r[0] for r in rows]); X=np.array([r[1] for r in rows])
start=n-200-1
recs=[]
for j in np.where(idx>=start)[0]:
    if j<60: continue
    b=ols(X[:j], np.array([logh[idx[k]+1] for k in range(j)]))["beta"]
    i=idx[j]
    recs.append({"date":str(nat.index[i+1].date()),
                 "pred":float(np.exp(X[j]@b)-1),"actual":float(h[i+1])})
df=pd.DataFrame(recs)
# reference levels (regions simultaneously under alert = oblast-hours / 24), recent regime
p=np.percentile(df.actual.values,[25,50,75])
def reg(x): return round(x/24,1)
df["abserr"]=(df.pred-df.actual).abs()
heavy=df[df.actual>=p[2]].sort_values("abserr").iloc[0]   # heavy day model called right
calm =df[df.actual>=5].sort_values("actual").iloc[0]      # calmest day in the window
miss =df.assign(under=df.actual-df.pred).sort_values("under",ascending=False).iloc[0]  # biggest surprise spike
out={
 "avg_regions_typical": reg(p[1]),
 "calm_regions": reg(p[0]), "heavy_regions": reg(p[2]),
 "examples":{
   "heavy":{"date":heavy.date,"pred_regions":reg(heavy.pred),"actual_regions":reg(heavy.actual)},
   "calm":{"date":calm.date,"pred_regions":reg(calm.pred),"actual_regions":reg(calm.actual)},
   "miss":{"date":miss.date,"pred_regions":reg(miss.pred),"actual_regions":reg(miss.actual)},
 },
 "mae_regions": round(float((df.pred-df.actual).abs().mean())/24,2),
}
json.dump(out, open(ROOT/"data/processed/forecast_examples.json","w"), indent=2, ensure_ascii=False)
print(json.dumps(out, indent=2, ensure_ascii=False))
