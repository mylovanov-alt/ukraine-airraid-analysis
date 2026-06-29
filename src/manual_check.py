#!/usr/bin/env python3
"""Manual eyeball check with verifiable links.

For given day(s) it lines up each independent alert start (a clickable Telegram
permalink to the official @air_alert_ua post) against the nearest canonical row
(exact values + its line number in official_data_en.csv + a GitHub link), so a
human can open both and confirm they describe the same alert.

Usage: python3 src/manual_check.py [YYYY-MM-DD ...]   (no args -> 2 random days)
Outputs HTML + CSV per day under data/processed/manual_check/.
"""
import sys, json, random, html
from datetime import datetime, timezone, timedelta
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parent.parent
WIN_START = datetime(2026,4,30,tzinfo=timezone.utc); WIN_END = datetime(2026,6,29,tzinfo=timezone.utc)
CHANNEL = "air_alert_ua"
GH = "https://github.com/Vadimkin/ukrainian-air-raid-sirens-dataset/blob/main/datasets/official_data_en.csv"

ind = pd.read_csv(ROOT/"data/processed/independent_events.csv")
ind["ts"] = pd.to_datetime(ind["ts"], utc=True)
ind = ind[ind.kind=="start"].copy()

can = pd.read_csv(ROOT/"data/canonical/official_data_en.csv")
can.insert(0, "file_line", range(2, len(can)+2))   # 1=header; data starts at line 2
can["started_at"] = pd.to_datetime(can["started_at"], utc=True)
can["finished_at"] = pd.to_datetime(can["finished_at"], utc=True)

OUTDIR = ROOT/"data/processed/manual_check"; OUTDIR.mkdir(parents=True, exist_ok=True)

days = sys.argv[1:]
if not days:
    random.seed(42); span=(WIN_END-WIN_START).days
    days=sorted({(WIN_START+timedelta(days=random.randrange(span))).strftime("%Y-%m-%d") for _ in range(4)})[:2]

def tme(mid): return f"https://t.me/{CHANNEL}/{int(mid)}"

for day in days:
    d0=datetime.fromisoformat(day+"T00:00:00+00:00"); d1=d0+timedelta(days=1)
    I=ind[(ind.ts>=d0)&(ind.ts<d1)].sort_values("ts").reset_index(drop=True)
    C=can[(can.started_at>=d0)&(can.started_at<d1)].copy()
    cv=C.started_at.astype("int64").values//10**9
    recs=[]
    for _,r in I.iterrows():
        s=r.ts.value//10**9
        if len(cv):
            j=int(np.argmin(np.abs(cv-s))); c=C.iloc[j]; delta=int(c.started_at.value//10**9 - s)
            recs.append(dict(time=r.ts.strftime("%H:%M:%S"), indep_region=r.region, msg_id=int(r.msg_id),
                tg_link=tme(r.msg_id), canon_line=int(c.file_line),
                canon_oblast=c.oblast, canon_raion=(c.raion if isinstance(c.raion,str) else ""),
                canon_level=c.level, canon_start=c.started_at.strftime("%H:%M:%S"),
                canon_finish=(c.finished_at.strftime("%H:%M:%S") if pd.notna(c.finished_at) else ""),
                delta_s=delta))
    df=pd.DataFrame(recs)
    df.to_csv(OUTDIR/f"{day}.csv", index=False)
    # HTML
    rows_html=[]
    for _,x in df.iterrows():
        ok = abs(x.delta_s)<=60
        color = "#e7f7e7" if ok else "#fdecea"
        rows_html.append(
          f"<tr style='background:{color}'>"
          f"<td>{x.time}</td>"
          f"<td>{html.escape(str(x.indep_region))}</td>"
          f"<td><a href='{x.tg_link}' target='_blank'>t.me/{CHANNEL}/{x.msg_id}</a></td>"
          f"<td>{html.escape(str(x.canon_raion) or str(x.canon_oblast))} <span style='color:#888'>({x.canon_level})</span></td>"
          f"<td>{x.canon_start}&nbsp;→&nbsp;{x.canon_finish}</td>"
          f"<td><a href='{GH}#L{x.canon_line}' target='_blank'>line {x.canon_line}</a></td>"
          f"<td style='text-align:right'>{x.delta_s:+d}s</td></tr>")
    matched=(df.delta_s.abs()<=60).mean()*100 if len(df) else float('nan')
    doc=f"""<!doctype html><meta charset=utf-8>
<title>Manual check {day}</title>
<body style="font-family:system-ui,Arial;margin:24px;max-width:1100px">
<h2>Manual eyeball check — {day} (UTC)</h2>
<p>Independent alert starts from the official channel
<a href="https://t.me/{CHANNEL}" target="_blank">@{CHANNEL} (Повітряна Тривога)</a>,
each lined up with the nearest row in the canonical
<a href="{GH}" target="_blank">Vadimkin official_data_en.csv</a>.
Green = matched within 60&nbsp;s. <b>{len(df)}</b> independent starts this day;
<b>{matched:.1f}%</b> matched within 60&nbsp;s.</p>
<p style="color:#a00"><b>Note:</b> the canonical CSV is ~20&nbsp;MB, so GitHub may not render it in-browser;
the exact row values are shown here, and the line number locates it in the file (open the raw file and jump to that line).</p>
<table cellspacing=0 cellpadding=6 style="border-collapse:collapse;width:100%;font-size:13px">
<tr style="background:#222;color:#fff;text-align:left">
<th>indep time</th><th>independent region (UK)</th><th>Telegram post (click)</th>
<th>canonical raion/oblast (EN)</th><th>canonical start→finish</th><th>canonical row</th><th>Δ start</th></tr>
{''.join(rows_html)}
</table></body>"""
    (OUTDIR/f"{day}.html").write_text(doc, encoding="utf-8")
    print(f"{day}: {len(df)} independent starts, {matched:.1f}% matched <=60s -> {OUTDIR}/{day}.html")
