"""Create the eeClass submission ZIP (code, database, README, requirements; no virtual env).

Run from the project folder:  python make_zip.py   ->  ../PDDS_Team1_dashboard.zip
"""

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / "PDDS_Team1_dashboard.zip"
SKIP_DIRS = {".venv", "__pycache__", ".pytest_cache", ".git"}
SKIP_FILES = {".DS_Store"}

with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zf:
    for path in sorted(ROOT.rglob("*")):
        rel = path.relative_to(ROOT)
        if path.is_dir() or path.name in SKIP_FILES:
            continue
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        zf.write(path, Path("PDDS_Team1_dashboard") / rel)
print(f"Wrote {OUT} ({OUT.stat().st_size / 1e6:.1f} MB)")
