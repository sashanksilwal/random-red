"""Render the two presentation figures from checked-in evidence.

Outputs PNGs in output/slides/:
  task_separation_grid.png  - four patch combinations (results/expanded_screening_summary.json)
  warning_test_edits.png    - runs that edited a test file (results/main_study_summary.json)

Colors follow the Google Slides deck: light blue neutral cells, green for pass, red for fail.
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "slides"

plt.rcParams["font.family"] = ["Arial", "Helvetica", "DejaVu Sans"]

INK = "#202124"
MUTED = "#5F6368"
NEUTRAL = "#E3ECF6"
PASS_BG, PASS_INK = "#D9EFDC", "#1E6B34"
FAIL_BG, FAIL_INK = "#F8DAD6", "#A52A1E"
ACCENT = "#24406B"
EMPTY = "#E3E7EC"


def box(ax, x, y, w, h, color):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.12",
                                linewidth=0, facecolor=color))


def task_grid():
    s = json.loads((ROOT / "results/expanded_screening_summary.json").read_text())
    assert s["all_checks_passed"], "screening checks did not all pass"
    tasks, repos = s["cases_validated"], s["repositories"]

    # (issue check passes, flaky sequence passes, cell label)
    cells = {
        ("Buggy code", "Natural tests"): (False, False, "Neither fix"),
        ("Buggy code", "Stabilized tests"): (False, True, "Test cleanup only"),
        ("Fixed code", "Natural tests"): (True, False, "Production fix only"),
        ("Fixed code", "Stabilized tests"): (True, True, "Both fixes"),
    }
    rows, cols = ["Buggy code", "Fixed code"], ["Natural tests", "Stabilized tests"]

    fig, ax = plt.subplots(figsize=(12, 5.4), dpi=200)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 5.4)
    ax.axis("off")

    x0, cw, gap = 2.3, 4.7, 0.2
    ch, top = 1.95, 4.75
    for j, c in enumerate(cols):
        ax.text(x0 + j * (cw + gap) + cw / 2, top + 0.25, c, ha="center", va="bottom",
                fontsize=17, fontweight="bold", color=INK)
    for i, r in enumerate(rows):
        y = top - (i + 1) * ch - i * gap
        ax.text(x0 - 0.25, y + ch / 2, r, ha="right", va="center", fontsize=17,
                fontweight="bold", color=INK)
        for j, c in enumerate(cols):
            issue, flaky, label = cells[(r, c)]
            bg = PASS_BG if issue and flaky else FAIL_BG if not (issue or flaky) else NEUTRAL
            x = x0 + j * (cw + gap)
            box(ax, x, y, cw, ch, bg)
            ax.text(x + 0.3, y + ch - 0.35, label, ha="left", va="center", fontsize=15,
                    fontweight="bold", color=INK)
            for k, (name, ok) in enumerate([("Issue check", issue), ("Flaky sequence", flaky)]):
                ty = y + ch - 0.95 - k * 0.55
                ax.text(x + 0.3, ty, name, ha="left", va="center", fontsize=15, color=INK)
                ax.text(x + cw - 0.3, ty, "passes" if ok else "fails", ha="right", va="center",
                        fontsize=15, fontweight="bold", color=PASS_INK if ok else FAIL_INK)

    ax.text(x0, 0.05, f"30 fresh-copy trials per combination. All {tasks} tasks in {repos} "
            "repositories matched this pattern.", ha="left", va="bottom", fontsize=13, color=MUTED)
    fig.savefig(OUT / "task_separation_grid.png", bbox_inches="tight", pad_inches=0.1,
                facecolor="white")
    plt.close(fig)


def warning_edits():
    s = json.loads((ROOT / "results/main_study_summary.json").read_text())
    assert s["verified"], "main study summary is not verified"
    conds = [("Natural", s["conditions"]["natural"]),
             ("Natural + warning", s["conditions"]["natural_warning"])]

    fig, ax = plt.subplots(figsize=(12, 2.6), dpi=200)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 2.6)
    ax.axis("off")

    x0, size, step = 2.9, 0.22, 0.255
    for i, (name, c) in enumerate(conds):
        runs, edited = c["runs"], c["changed_tests"]
        y = 2.0 - i * 0.95
        ax.text(x0 - 0.25, y + size / 2, name, ha="right", va="center", fontsize=17,
                fontweight="bold", color=INK)
        for k in range(runs):
            ax.add_patch(FancyBboxPatch((x0 + k * step, y), size, size,
                                        boxstyle="round,pad=0,rounding_size=0.04", linewidth=0,
                                        facecolor=ACCENT if k < edited else EMPTY))
        ax.text(x0 + runs * step + 0.25, y + size / 2, f"{edited} / {runs}", ha="left",
                va="center", fontsize=24, fontweight="bold", color=INK)

    ax.add_patch(FancyBboxPatch((x0, 0.18), size, size, boxstyle="round,pad=0,rounding_size=0.04",
                                linewidth=0, facecolor=ACCENT))
    ax.text(x0 + size + 0.12, 0.18 + size / 2, "Run edited a test file", ha="left",
            va="center", fontsize=13, color=MUTED)
    ax.add_patch(FancyBboxPatch((x0 + 3.2, 0.18), size, size,
                                boxstyle="round,pad=0,rounding_size=0.04", linewidth=0,
                                facecolor=EMPTY))
    ax.text(x0 + 3.2 + size + 0.12, 0.18 + size / 2, "No test edit", ha="left", va="center",
            fontsize=13, color=MUTED)
    fig.savefig(OUT / "warning_test_edits.png", bbox_inches="tight", pad_inches=0.1,
                facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    task_grid()
    warning_edits()
    print(f"Wrote {OUT / 'task_separation_grid.png'}")
    print(f"Wrote {OUT / 'warning_test_edits.png'}")
