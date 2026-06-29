#!/usr/bin/env python3
"""End-to-end pipeline: ONE command downloads the data, runs the full analysis,
and builds every report.

    python run_all.py                 # download (if needed) + analyse + build all reports
    python run_all.py --report-only   # rebuild reports from the last run's outputs
    python run_all.py --no-reports     # analysis only

Each stage is a small, inspectable script in src/ run as a subprocess, so this
literally reproduces the study from the canonical public dataset. Everything is
pure NumPy / pandas / matplotlib (+ Telethon only for the optional independent
verification, which is NOT part of this pipeline).
"""
import sys, subprocess, urllib.request, argparse, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC  = ROOT/"src"; PY = sys.executable
LOGS = ROOT/"data/processed/logs"; LOGS.mkdir(parents=True, exist_ok=True)

DATA = [
    ("data/canonical/official_data_en.csv",
     "https://raw.githubusercontent.com/Vadimkin/ukrainian-air-raid-sirens-dataset/main/datasets/official_data_en.csv"),
    ("data/canonical/ukr_admin2.geojson",
     "https://raw.githubusercontent.com/Vadimkin/ukrainian-air-raid-sirens-dataset/main/example/ukr_admin2.geojson"),
]

# (script, description) — strict dependency order
ANALYSIS = [
    ("build_panel",          "Build oblast / raion / national daily panels"),
    ("profile_canonical",    "Descriptive profiling (figs 01–05)"),
    ("pillar1_danger",       "Pillar 1 — oblast danger drivers (figs 06–07)"),
    ("pillar2_temporal",     "Pillar 2 — national temporal structure (figs 08–09)"),
    ("pillar3_hazard",       "Pillar 3 — self-exciting forecast + hazard (fig 10)"),
    ("stats_tests",          "Significance tests (DM, bootstrap, permutation)"),
    ("raion_geo",            "Geocode raions from the boundary file"),
    ("pillar1_raion",        "Pillar 1 (raion) — drivers + within-oblast (figs 11–13)"),
    ("pillar2_raion",        "Pillar 2 (raion) — burstiness decomposition + trend (figs 14–15)"),
    ("pillar3_raion",        "Pillar 3 (raion) — next-day hazard"),
    ("forecast_examples",    "Concrete forecast examples"),
    ("pillar3b_burst_horizon","Burst warning-horizon analysis (fig 16)"),
    ("pillar4_stockpile",    "Pillar 4 — stockpile model of rear salvos (figs 17–18)"),
    ("findings",             "Consistency guard (warns if a claim no longer matches the data)"),
]
REPORTS = [
    ("make_report_technical",        "report_technical.html (oblast, technical)"),
    ("make_report_raion_standalone", "report_raion_standalone.html (raion, readable)"),
    ("make_report_public_uk",        "report_public_uk.html (public, Ukrainian)"),
    ("make_report_raion",            "report_raion.html (oblast-vs-raion comparison)"),
    ("make_paper",                   "paper.html (academic memo with formulas)"),
]

def fetch():
    for rel,url in DATA:
        p = ROOT/rel
        if p.exists() and p.stat().st_size>0:
            print(f"  ✓ {rel} (cached)"); continue
        p.parent.mkdir(parents=True, exist_ok=True)
        print(f"  ↓ downloading {rel} …"); urllib.request.urlretrieve(url, p)
        print(f"    {p.stat().st_size//1024} KB")

def run(stage):
    name, desc = stage
    t=time.time()
    r = subprocess.run([PY, str(SRC/f"{name}.py")], cwd=ROOT, capture_output=True, text=True)
    (LOGS/f"{name}.log").write_text((r.stdout or "")+(("\n[stderr]\n"+r.stderr) if r.returncode else ""))
    flag = "✓" if r.returncode==0 else "✗"
    print(f"  {flag} {desc}  ({time.time()-t:.0f}s)")
    if r.returncode:
        print("\n".join("    "+l for l in (r.stderr or "").strip().splitlines()[-6:]))
        sys.exit(f"stage '{name}' failed.")

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--report-only",action="store_true")
    ap.add_argument("--no-reports",action="store_true"); a=ap.parse_args()
    t0=time.time()
    if not a.report_only:
        print("[1/3] data"); fetch()
        print("[2/3] analysis"); [run(s) for s in ANALYSIS]
    if not a.no_reports:
        print("[3/3] reports"); [run(s) for s in REPORTS]
    print(f"\nDone in {time.time()-t0:.0f}s. Reports written to {ROOT}:")
    for f in ["report_public_uk.html","report_raion_standalone.html","report_technical.html",
              "report_raion.html","paper.html"]:
        if (ROOT/f).exists(): print(f"  • {f}")

if __name__=="__main__":
    main()
