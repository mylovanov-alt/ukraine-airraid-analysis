#!/usr/bin/env python3
"""Synthetic 'geography reversed' dataset.

Ground truth we inject: alert burden is HIGHEST FAR from the front (rear/western
raions and oblasts most alerted; front raions/oblasts least).  Both the OBLAST
driver regression (stats_tests.py -> stats_summary.json) and the RAION driver
regression (pillar1_raion.py -> pillar1_raion_summary.json) should therefore
report a POSITIVE coefficient on front_dist_km, and findings.py should print the
CONSISTENCY WARNING that distance-to-front is no longer the dominant driver.

We control ONLY which regions get more alert-hours; distances are computed by the
pipeline itself (raion_geo.py for raions; pillar1_danger.py's OBL centroids for
oblasts). We emit clean alert intervals whose total hours INCREASE with front
distance, schema-identical to the canonical file.
"""
import numpy as np, pandas as pd, math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
rng = np.random.default_rng(7)

# ---- oblast front distances: replicate pillar1_danger.py exactly ----
OBL = {
"Vinnytska oblast":(49.2,28.5),"Volynska oblast":(51.0,25.3),
"Dnipropetrovska oblast":(48.5,34.8),"Donetska oblast":(48.0,37.8),
"Zhytomyrska oblast":(50.4,28.4),"Zakarpatska oblast":(48.4,23.0),
"Zaporizka oblast":(47.4,35.4),"Ivano-Frankivska oblast":(48.7,24.7),
"Kyivska oblast":(50.1,30.6),"Kyiv City":(50.45,30.52),
"Kirovohradska oblast":(48.5,32.3),"Luhanska oblast":(48.6,39.3),
"Lvivska oblast":(49.6,23.9),"Mykolaivska oblast":(47.3,31.5),
"Odeska oblast":(46.5,30.7),"Poltavska oblast":(49.6,34.0),
"Rivnenska oblast":(50.6,26.3),"Sumska oblast":(50.9,34.0),
"Ternopilska oblast":(49.4,25.7),"Kharkivska oblast":(49.8,36.3),
"Khersonska oblast":(46.6,33.3),"Khmelnytska oblast":(49.4,27.0),
"Cherkaska oblast":(49.0,31.5),"Chernivetska oblast":(48.3,25.9),
"Chernihivska oblast":(51.5,31.3),
}
FRONT=[(49.99,36.23),(49.7,37.6),(48.6,38.0),(48.28,37.18),(47.57,35.79),
       (46.6,32.6),(51.2,34.3),(52.0,33.2),(47.4,39.0)]
def hav(lat1,lon1,lat2,lon2):
    R=6371.0;p=math.pi/180
    a=(math.sin((lat2-lat1)*p/2)**2+math.cos(lat1*p)*math.cos(lat2*p)*math.sin((lon2-lon1)*p/2)**2)
    return 2*R*math.asin(math.sqrt(a))
obl_fd={o:min(hav(la,lo,fa,fo) for fa,fo in FRONT) for o,(la,lo) in OBL.items()}

# ---- raion front distances: from the pipeline's own raion_geo.csv ----
geo=pd.read_csv(ROOT/"data/processed/raion_geo.csv")
geo["key"]=geo.adm2_en.str.lower().str.strip()
# real (oblast,raion) pairs present in the canonical data, matched to geo
real=pd.read_csv(ROOT.parent.parent/"data/canonical/official_data_en.csv",
                 usecols=["oblast","raion","level"])
rpairs=real[real.level=="raion"][["oblast","raion"]].drop_duplicates()
rpairs["key"]=rpairs.raion.str.replace(" raion","",case=False).str.lower().str.strip()
rpairs=rpairs.merge(geo[["key","front_dist_km"]],on="key",how="inner")  # matched raions only

def iso(ts): return pd.Timestamp(ts).strftime("%Y-%m-%d %H:%M:%S+00:00")

rows=[]

# =========================================================================
# 1) OBLAST-LEVEL rows, 2022-03-15 .. 2026-06-28.
#    Daily probability of an alert and its length INCREASE with front distance.
#    -> rear oblasts accumulate far more alert-hours -> oblast burden rises with
#       front_dist_km -> stats_summary front beta POSITIVE -> warning fires.
# =========================================================================
fd_o = np.array(list(obl_fd.values()))
o_lo, o_hi = fd_o.min(), fd_o.max()
days_full = pd.date_range("2022-03-15","2026-06-27",freq="D",tz="UTC")
for o,fd in obl_fd.items():
    w = (fd - o_lo)/(o_hi - o_lo)          # 0 (front) .. 1 (rear)
    p_day = 0.06 + 0.55*w                  # rear oblasts alert most days
    base_len = 0.4 + 3.2*w                 # hours, rear alerts longer
    for d in days_full:
        if rng.random() < p_day:
            n_ev = rng.integers(1, 2 + int(round(3*w)))
            for _ in range(n_ev):
                hh = rng.integers(0,24); mm = rng.integers(0,60)
                s = d + pd.Timedelta(hours=int(hh), minutes=int(mm))
                length_h = max(0.17, rng.gamma(2.0, base_len/2.0))
                f = s + pd.Timedelta(minutes=int(round(length_h*60)))
                rows.append((o,"","","oblast",iso(s),iso(f),"official"))

# =========================================================================
# 2) RAION-LEVEL rows, district-era window 2025-12-01 .. 2026-06-28.
#    Number AND length of alerts per raion INCREASE with front distance.
#    -> rear raions: many long alerts; front raions: few short ones.
# =========================================================================
fd_r = rpairs.front_dist_km.values
r_lo, r_hi = fd_r.min(), fd_r.max()
rdays = pd.date_range("2025-12-01","2026-06-28",freq="D",tz="UTC")
for row in rpairs.itertuples():
    fd = row.front_dist_km
    w = (fd - r_lo)/(r_hi - r_lo)          # 0 (front) .. 1 (rear)
    p_day = 0.05 + 0.70*w                  # rear raions alert most days
    base_len = 0.3 + 4.5*w                 # rear alerts much longer
    for d in rdays:
        if rng.random() < p_day:
            n_ev = rng.integers(1, 2 + int(round(4*w)))
            for _ in range(n_ev):
                hh = rng.integers(0,24); mm = rng.integers(0,60)
                s = d + pd.Timedelta(hours=int(hh), minutes=int(mm))
                length_h = max(0.17, rng.gamma(2.0, base_len/2.0))
                f = s + pd.Timedelta(minutes=int(round(length_h*60)))
                rows.append((row.oblast, row.raion,"","raion",iso(s),iso(f),"official"))

# =========================================================================
# 3) a handful of HROMADA rows so the 'level' set matches the schema.
# =========================================================================
for row in rpairs.head(20).itertuples():
    for k in range(3):
        d = rdays[rng.integers(0,len(rdays))]
        s = d + pd.Timedelta(hours=int(rng.integers(0,24)))
        f = s + pd.Timedelta(minutes=30)
        rows.append((row.oblast, row.raion, f"{row.raion} hromada","hromada",iso(s),iso(f),"official"))

out=pd.DataFrame(rows, columns=["oblast","raion","hromada","level","started_at","finished_at","source"])
out=out.sort_values("started_at").reset_index(drop=True)
out.to_csv(ROOT/"data/canonical/official_data_en.csv", index=False)
print("synthetic rows:", len(out))
print(out.level.value_counts().to_string())
# quick ground-truth check: burden vs distance correlation we INJECTED
chk = out[out.level=="raion"].copy()
chk["s"]=pd.to_datetime(chk.started_at,utc=True); chk["f"]=pd.to_datetime(chk.finished_at,utc=True)
chk["hrs"]=(chk.f-chk.s).dt.total_seconds()/3600
agg=chk.groupby("raion").hrs.sum().reset_index()
agg["key"]=agg.raion.str.replace(" raion","",case=False).str.lower().str.strip()
agg=agg.merge(geo[["key","front_dist_km"]],on="key")
print("INJECTED raion corr(front_dist, total_hours) =",
      round(np.corrcoef(agg.front_dist_km, agg.hrs)[0,1],3), "(should be strongly POSITIVE)")
