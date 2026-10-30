"""Compile the ACM report and check the assignment's maximum page count."""
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "midpoint/random_red_midpoint.tex"
OUTPUT = ROOT / "output/pdf"


def main():
    if not shutil.which("tectonic"):
        raise SystemExit("Tectonic is required: https://tectonic-typesetting.github.io/")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    subprocess.run(["tectonic", "--keep-logs", "--outdir", str(OUTPUT), str(SOURCE)], cwd=SOURCE.parent, check=True)
    pdf = OUTPUT / "random_red_midpoint.pdf"
    if not pdf.is_file() or pdf.stat().st_size == 0:
        raise SystemExit("Compiler returned without a nonempty PDF")
    if shutil.which("pdfinfo"):
        info = subprocess.check_output(["pdfinfo", str(pdf)], text=True)
        pages = int(re.search(r"^Pages:\s+(\d+)", info, re.MULTILINE).group(1))
        if pages > 8:
            raise SystemExit(f"Report exceeds assignment limit: {pages} pages")
        print(f"Built {pdf} ({pages} pages; within eight-page limit)")
    else:
        print(f"Built {pdf}; pdfinfo unavailable, check the eight-page limit manually")


if __name__ == "__main__":
    main()
