#!/usr/bin/env python3
"""Parse the independently-collected @air_alert_ua messages into alert events and
verify the canonical Vadimkin 'official' dataset against them over the same window.

Outputs:
  data/processed/independent_events.csv   parsed start/end region-events
  data/processed/verdict.json             machine-readable comparison metrics
  figures/daily_counts.png                independent vs canonical daily alert starts
Prints a human verdict.
"""
import json, re, math
from datetime import datetime, timezone, timedelta
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
RAW  = ROOT/"data/raw/airalert_raw.jsonl"
CANON= ROOT/"data/canonical/official_data_en.csv"
(ROOT/"data/processed").mkdir(parents=True, exist_ok=True)
(ROOT/"figures").mkdir(parents=True, exist_ok=True)

WIN_START = datetime(2026,4,30,tzinfo=timezone.utc)
WIN_END   = datetime(2026,6,29,tzinfo=timezone.utc)   # full days 04-30 .. 06-28

START_KEY = "Повітряна тривога в"
END_KEY   = "Відбій тривоги в"

def clean_region(s):
    s = s.replace("**","").strip()
    s = s.split("\n")[0]
    s = s.strip(" .:")
    return s

def extract_regions(text, key):
    """Return list of region strings for a start/end message (expands bullets)."""
    i = text.find(key)
    if i < 0: return []
    tail = text[i+len(key):]
    # multi-region bulleted block: lines beginning with •
    if "•" in tail[:200]:
        regions=[]
        for part in tail.split("•")[1:]:
            r = clean_region(part)
            if r: regions.append(r)
        return regions
    return [clean_region(tail)]

# ---------- parse independent ----------
rows = [json.loads(l) for l in open(RAW, encoding="utf-8")]
events=[]
for r in rows:
    t = r["text"] or ""
    dt = datetime.fromisoformat(r["date"])
    if START_KEY in t:
        for reg in extract_regions(t, START_KEY):
            events.append((dt, "start", reg, r["id"]))
    elif END_KEY in t:
        for reg in extract_regions(t, END_KEY):
            events.append((dt, "end", reg, r["id"]))
ind = pd.DataFrame(events, columns=["ts","kind","region","msg_id"])
ind.to_csv(ROOT/"data/processed/independent_events.csv", index=False)
ind_starts = ind[ind.kind=="start"].copy()
# clip to full-day window
mask = (ind_starts.ts>=WIN_START)&(ind_starts.ts<WIN_END)
ind_starts = ind_starts[mask]

# ---------- load canonical ----------
can = pd.read_csv(CANON)
can["started_at"]=pd.to_datetime(can["started_at"], utc=True)
can_w = can[(can.started_at>=WIN_START)&(can.started_at<WIN_END)].copy()

# ---------- volume ----------
N_ind = len(ind_starts); N_can = len(can_w)
print(f"window: {WIN_START.date()} .. {WIN_END.date()}  (full days)")
print(f"independent alert starts: {N_ind}")
print(f"canonical alert rows    : {N_can}")
print(f"ratio independent/canonical: {N_ind/N_can:.3f}")

# ---------- daily counts ----------
di = ind_starts.set_index("ts").resample("1D").size().rename("independent")
dc = can_w.set_index("started_at").resample("1D").size().rename("canonical")
daily = pd.concat([di,dc],axis=1).fillna(0)
r = np.corrcoef(daily.independent, daily.canonical)[0,1]
mape = (np.abs(daily.independent-daily.canonical)/daily.canonical.replace(0,np.nan)).mean()
print(f"\ndaily-count Pearson r: {r:.4f}")
print(f"daily mean abs % diff: {mape*100:.1f}%")

# ---------- temporal alignment (national nearest-neighbour) ----------
a = np.sort(ind_starts.ts.astype("int64").values//10**9)   # unix sec
b = np.sort(can_w.started_at.astype("int64").values//10**9)
idx = np.searchsorted(a, b)
idx = np.clip(idx,1,len(a)-1)
left=a[idx-1]; right=a[idx]
delta = np.minimum(np.abs(b-left), np.abs(b-right))
within60 = (delta<=60).mean(); within120=(delta<=120).mean()
print(f"\ncanonical starts with an independent start within ±60s : {within60*100:.1f}%")
print(f"canonical starts with an independent start within ±120s: {within120*100:.1f}%")
print(f"median nearest-neighbour delta: {np.median(delta):.0f}s")

# ---------- figure ----------
fig,ax=plt.subplots(figsize=(11,4))
ax.plot(daily.index, daily.independent, label=f"independent (@air_alert_ua)  n={N_ind}", lw=1.6)
ax.plot(daily.index, daily.canonical,   label=f"canonical (Vadimkin official) n={N_can}", lw=1.6, ls="--")
ax.set_title("Daily air-raid alert starts — independent collection vs canonical dataset (2026-04-30..06-28)")
ax.set_ylabel("alert starts / day"); ax.legend(); fig.autofmt_xdate(); fig.tight_layout()
fig.savefig(ROOT/"figures/daily_counts.png", dpi=120)

verdict={"window":[str(WIN_START.date()),str(WIN_END.date())],
  "n_independent_starts":int(N_ind),"n_canonical_rows":int(N_can),
  "ratio_ind_over_can":round(N_ind/N_can,4),
  "daily_pearson_r":round(float(r),4),"daily_mean_abs_pct_diff":round(float(mape),4),
  "match_within_60s":round(float(within60),4),"match_within_120s":round(float(within120),4),
  "median_nn_delta_s":int(np.median(delta))}
json.dump(verdict, open(ROOT/"data/processed/verdict.json","w"), indent=2)
print("\nverdict.json + figures/daily_counts.png written")
