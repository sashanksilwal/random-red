"""Compile an ACM report and check the assignment's maximum page count.

Usage: python3 scripts/build_report.py [midpoint|final]   (default: midpoint)
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {name: ROOT / f"midpoint/random_red_{name}.tex" for name in ("midpoint", "final")}
OUTPUT = ROOT / "output/pdf"


LIMITS = {"midpoint": 8, "final": 10}


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "midpoint"
    if name not in SOURCES or len(sys.argv) > 2:
        raise SystemExit(__doc__)
    SOURCE = SOURCES[name]
    if not shutil.which("tectonic"):
        raise SystemExit("Tectonic is required: https://tectonic-typesetting.github.io/")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    subprocess.run(["tectonic", "--keep-logs", "--outdir", str(OUTPUT), str(SOURCE)], cwd=SOURCE.parent, check=True)
    pdf = OUTPUT / (SOURCE.stem + ".pdf")
    if not pdf.is_file() or pdf.stat().st_size == 0:
        raise SystemExit("Compiler returned without a nonempty PDF")
    limit = LIMITS[name]
    if shutil.which("pdfinfo"):
        info = subprocess.check_output(["pdfinfo", str(pdf)], text=True)
        pages = int(re.search(r"^Pages:\s+(\d+)", info, re.MULTILINE).group(1))
        if pages > limit:
            raise SystemExit(f"Report exceeds assignment limit: {pages} pages (limit {limit})")
        print(f"Built {pdf} ({pages} pages; within {limit}-page limit)")
    else:
        print(f"Built {pdf}; pdfinfo unavailable, check the {limit}-page limit manually")


if __name__ == "__main__":
    main()
