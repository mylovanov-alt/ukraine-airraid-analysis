#!/usr/bin/env python3
"""Build raion centroids + distance-to-front from the dataset's own admin-2 geojson
(example/ukr_admin2.geojson, 139 raions). Real geocoding — centroids computed from
the polygons (the file's center_lat/lon are null). Writes data/processed/raion_geo.csv.
"""
import json, math, urllib.request
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parent.parent
GEO = ROOT/"data/canonical/ukr_admin2.geojson"
URL = "https://raw.githubusercontent.com/Vadimkin/ukrainian-air-raid-sirens-dataset/main/example/ukr_admin2.geojson"
if not GEO.exists():
    GEO.parent.mkdir(parents=True, exist_ok=True); print("downloading admin2 geojson ..."); urllib.request.urlretrieve(URL, GEO)

FRONT=[(49.99,36.23),(49.7,37.6),(48.6,38.0),(48.28,37.18),(47.57,35.79),
       (46.6,32.6),(51.2,34.3),(52.0,33.2),(47.4,39.0)]
def hav(lat1,lon1,lat2,lon2):
    R=6371.0;p=math.pi/180
    a=(math.sin((lat2-lat1)*p/2)**2+math.cos(lat1*p)*math.cos(lat2*p)*math.sin((lon2-lon1)*p/2)**2)
    return 2*R*math.asin(math.sqrt(a))

def ring_pts(geom):
    pts=[]
    if geom["type"]=="Polygon":
        for ring in geom["coordinates"]: pts += ring
    elif geom["type"]=="MultiPolygon":
        for poly in geom["coordinates"]:
            for ring in poly: pts += ring
    return pts

g=json.load(open(GEO))
rows=[]
for f in g["features"]:
    p=f["properties"]; pts=ring_pts(f["geometry"])
    if not pts: continue
    arr=np.array(pts,float)               # [lon,lat]
    lon=float(arr[:,0].mean()); lat=float(arr[:,1].mean())
    fd=min(hav(lat,lon,fa,fo) for fa,fo in FRONT)
    rows.append({"adm2_en":p["adm2_name"],"adm2_uk":p.get("adm2_name1"),
                 "oblast_en":p["adm1_name"],"area_sqkm":p.get("area_sqkm"),
                 "lat":round(lat,4),"lon":round(lon,4),"front_dist_km":round(fd,1)})
df=pd.DataFrame(rows)
df.to_csv(ROOT/"data/processed/raion_geo.csv", index=False)
print("raions geocoded:",len(df))
print(df.sort_values("front_dist_km").head(8)[["adm2_en","oblast_en","front_dist_km"]].to_string(index=False))
print("...farthest:")
print(df.sort_values("front_dist_km").tail(4)[["adm2_en","oblast_en","front_dist_km"]].to_string(index=False))
