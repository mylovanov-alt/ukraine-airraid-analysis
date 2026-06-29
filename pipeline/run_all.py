#!/usr/bin/env python3
"""Thin wrapper. The pipeline now lives at the project root (single source of truth).
This just runs ../run_all.py so `python3 pipeline/run_all.py [...]` still works.

    python3 pipeline/run_all.py                 # download + analyse + build all reports
    python3 pipeline/run_all.py --report-only
    python3 pipeline/run_all.py --no-reports
"""
import subprocess, sys
from pathlib import Path
root = Path(__file__).resolve().parent.parent
sys.exit(subprocess.run([sys.executable, str(root/"run_all.py"), *sys.argv[1:]], cwd=root).returncode)
