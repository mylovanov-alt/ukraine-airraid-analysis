#!/usr/bin/env python3
"""Pillar 1 — Where is it dangerous, and why.

Tests the hypothesis: oblast alert burden is driven by FRONT-LINE PROXIMITY and
STRATEGIC/INDUSTRIAL value, NOT by population or population density.

Covariates:
  population_k, area_km2  : State Statistics Service of Ukraine, 2022 estimates (rounded).
  centroid lat/lon        : approximate oblast geographic centres.
  front_dist_km           : great-circle distance from centroid to nearest point on an
                            approximate 2024-2026 contact line / threat-origin border
                            (anchor set below). Analyst-constructed; documented.
  industrial              : 1 = major heavy-industry / energy / port / logistics oblast
                            (analyst-coded, documented), else 0.
Burden = mean oblast-hours under alert per day (from panel_oblast_daily.csv).
"""
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import sys; sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_stats import ols, zscore

ROOT = Path(__file__).resolve().parent.parent

# name: (population_k, area_km2, lat, lon, industrial)
OBL = {
"Vinnytska oblast":(1530,26513,49.2,28.5,0),"Volynska oblast":(1027,20144,51.0,25.3,0),
"Dnipropetrovska oblast":(3107,31914,48.5,34.8,1),"Donetska oblast":(4060,26517,48.0,37.8,1),
"Zhytomyrska oblast":(1206,29832,50.4,28.4,0),"Zakarpatska oblast":(1250,12777,48.4,23.0,0),
"Zaporizka oblast":(1666,27180,47.4,35.4,1),"Ivano-Frankivska oblast":(1361,13900,48.7,24.7,0),
"Kyivska oblast":(1789,28131,50.1,30.6,1),"Kyiv City":(2962,839,50.45,30.52,1),
"Kirovohradska oblast":(921,24588,48.5,32.3,0),"Luhanska oblast":(2122,26684,48.6,39.3,1),
"Lvivska oblast":(2498,21833,49.6,23.9,1),"Mykolaivska oblast":(1108,24598,47.3,31.5,1),
"Odeska oblast":(2351,33310,46.5,30.7,1),"Poltavska oblast":(1372,28748,49.6,34.0,1),
"Rivnenska oblast":(1148,20047,50.6,26.3,0),"Sumska oblast":(1035,23834,50.9,34.0,0),
"Ternopilska oblast":(1037,13823,49.4,25.7,0),"Kharkivska oblast":(2598,31415,49.8,36.3,1),
"Khersonska oblast":(1011,28461,46.6,33.3,0),"Khmelnytska oblast":(1224,20645,49.4,27.0,0),
"Cherkaska oblast":(1178,20900,49.0,31.5,0),"Chernivetska oblast":(890,8097,48.3,25.9,0),
"Chernihivska oblast":(959,31865,51.5,31.3,0),
}
# approximate 2024-2026 contact line / threat-origin anchors (lat, lon)
FRONT = [(49.99,36.23),(49.7,37.6),(48.6,38.0),(48.28,37.18),(47.57,35.79),
         (46.6,32.6),(51.2,34.3),(52.0,33.2),(47.4,39.0)]

def haversine(lat1,lon1,lat2,lon2):
    R=6371.0; p=np.pi/180
    a=(np.sin((lat2-lat1)*p/2)**2 + np.cos(lat1*p)*np.cos(lat2*p)*np.sin((lon2-lon1)*p/2)**2)
    return 2*R*np.arcsin(np.sqrt(a))

cov = pd.DataFrame([{"oblast":k,"pop_k":v[0],"area":v[1],"lat":v[2],"lon":v[3],"industrial":v[4]}
                    for k,v in OBL.items()])
cov["density"]=cov.pop_k*1000/cov.area
cov["front_dist_km"]=[min(haversine(r.lat,r.lon,fa,fo) for fa,fo in FRONT) for r in cov.itertuples()]

# burden
ob = pd.read_csv(ROOT/"data/processed/panel_oblast_daily.csv", parse_dates=["date"])
burden = ob.groupby("oblast").agg(hours_per_day=("hours","mean"),
                                  night_share=("night_hours","sum")).reset_index()
nh = ob.groupby("oblast").agg(h=("hours","sum"), nh=("night_hours","sum")).reset_index()
nh["night_share"]=nh.nh/nh.h
burden = burden.drop(columns="night_share").merge(nh[["oblast","night_share"]], on="oblast")
d = cov.merge(burden, on="oblast")
d = d[d.oblast!="Luhanska oblast"].reset_index(drop=True)   # occupied: permanent siren excluded, ~no data

# ---- standardized OLS ----
d["y"]=np.log(d.hours_per_day)
preds=["front_dist_km","industrial","pop_k","density"]
Z=np.column_stack([np.ones(len(d))]+[zscore(d[p].values) for p in preds])
res=ols(Z, zscore(d.y.values))
print("Standardized OLS — outcome: z(log mean oblast-hours/day),  n =",len(d))
print(f"{'term':16s} {'beta':>7s} {'se':>6s} {'t':>6s}")
for name,b,se,t in zip(["intercept"]+preds,res['beta'],res['se'],res['t']):
    print(f"{name:16s} {b:7.3f} {se:6.3f} {t:6.2f}")
print(f"R^2 = {res['r2']:.3f}")
print("\nUnivariate Pearson r with burden (log hours/day):")
for p in preds:
    r=np.corrcoef(zscore(d[p].values), d.y.values)[0,1]; print(f"  {p:16s} r = {r:+.3f}")

# ---- danger change over time: 2022 vs 2026 ----
ob["yr"]=ob.date.dt.year
rank=ob[ob.oblast!="Luhanska oblast"].groupby(["oblast","yr"]).hours.mean().unstack()
top=rank.mean(axis=1).sort_values(ascending=False)
print("\nTop-8 most dangerous oblasts (mean hours/day, all years):")
print(top.head(8).round(2).to_string())

# ---- figures ----
fig,(a1,a2)=plt.subplots(1,2,figsize=(13,5))
a1.scatter(d.front_dist_km, d.hours_per_day, s=40, c=np.where(d.industrial==1,"#c0392b","#2c3e50"))
for r in d.itertuples():
    a1.annotate(r.oblast.replace(" oblast",""), (r.front_dist_km, r.hours_per_day), fontsize=7, alpha=.7)
a1.set_xlabel("distance to front line (km)"); a1.set_ylabel("mean hours under alert / day")
a1.set_title("Danger vs front-line distance (red = industrial)")
a2.scatter(d.density, d.hours_per_day, s=40, c="#2c3e50")
a2.set_xlabel("population density (people/km²)"); a2.set_ylabel("mean hours under alert / day")
a2.set_title("Danger vs population density (no relationship)")
fig.tight_layout(); fig.savefig(ROOT/"figures/06_danger_drivers.png", dpi=120)

fig,ax=plt.subplots(figsize=(9,7))
order=top.head(15).index[::-1]
y22=rank.reindex(order)[2022]; y26=rank.reindex(order)[2026]
yp=np.arange(len(order))
ax.hlines(yp, y22, y26, color="#bbb", zorder=1)
ax.scatter(y22, yp, color="#3498db", label="2022", zorder=2)
ax.scatter(y26, yp, color="#c0392b", label="2026", zorder=2)
ax.set_yticks(yp); ax.set_yticklabels([o.replace(" oblast","") for o in order])
ax.set_xlabel("mean hours under alert / day"); ax.set_title("Danger by oblast: 2022 vs 2026"); ax.legend()
fig.tight_layout(); fig.savefig(ROOT/"figures/07_danger_change.png", dpi=120)

d.round(2).to_csv(ROOT/"data/processed/pillar1_oblast_table.csv", index=False)
print("\nfigures 06,07 + pillar1_oblast_table.csv written")
