"""Draw an accessible vector figure from the verified test-order evidence."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

ROOT = Path(__file__).resolve().parents[1]
PASS = "#e7eee9"
FAIL = "#ead8d3"
INK = "#232323"


def main():
    data = json.loads((ROOT / "results/test_order_screening.json").read_text())
    assert data["all_checks_passed"]
    plt.rcParams.update({"font.family": "STIXGeneral", "font.size": 9,
                         "pdf.fonttype": 42, "ps.fonttype": 42,
                         "text.color": INK})
    fig = plt.figure(figsize=(7.05, 2.24))
    left = fig.add_axes([.005, .045, .37, .94])
    right = fig.add_axes([.405, .045, .59, .94])
    for ax in [left, right]:
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis("off")
    left.text(0, .97, "(a) Why order changes the result", weight="bold", va="top")
    left.text(0, .80, "P changes shared state; V reads that state.", fontsize=9)

    def node(x, y, text, fill):
        left.add_patch(Rectangle((x, y), .36, .19, facecolor=fill,
                                 edgecolor="#777777", linewidth=.6))
        left.text(x + .18, y + .095, text, ha="center", va="center", fontsize=9)

    for y, first, second in [(.49, "V passes", "P runs"), (.16, "P runs", "V fails")]:
        node(.015, y, first, PASS if first == "V passes" else "#f5f5f5")
        node(.59, y, second, FAIL if second == "V fails" else "#f5f5f5")
        left.add_patch(FancyArrowPatch((.39, y + .095), (.575, y + .095),
                                      arrowstyle="-|>", mutation_scale=9,
                                      color=INK, linewidth=.8))
    left.text(.01, .08, "Fresh state at the start of each command", fontsize=8.5)

    right.text(0, .97, "(b) Victim-test passes / trials", weight="bold", va="top")
    row_labels = ["Observed", "ljson (2017)", "ljson (2019)"]
    case_ids = ["observed-order", "ljson-empty-order", "ljson-construction-order"]
    x0, width, height = .36, .15, .17
    right.text(x0 + width, .80, "Natural tests", ha="center")
    right.text(x0 + 3 * width, .80, "Stabilized tests", ha="center")
    for j, label in enumerate(["V → P", "P → V", "V → P", "P → V"]):
        right.text(x0 + (j + .5) * width, .67, label, ha="center", fontsize=8.5)
    for i, (case_id, label) in enumerate(zip(case_ids, row_labels)):
        case = next(c for c in data["cases"] if c["case"] == case_id)
        natural = next(v for v in case["variants"] if v["variant"] in ("natural", "natural_buggy"))
        stable = next(v for v in case["variants"] if v["variant"] in ("stabilized", "stabilized_buggy"))
        y = .43 - i * .18
        right.text(.005, y + height / 2, label, va="center", fontsize=9)
        for j, (variant, order) in enumerate([(natural, "passing_order"), (natural, "failing_order"),
                                              (stable, "passing_order"), (stable, "failing_order")]):
            counts = variant["victim_counts"][order]
            passed, total = counts["passed"], sum(counts.values())
            assert total == data["trials_per_order_variant"] == 30
            right.add_patch(Rectangle((x0 + j * width, y), width - .008, height,
                                      facecolor=PASS if passed == total else FAIL,
                                      edgecolor="white", linewidth=.5))
            right.text(x0 + (j + .5) * width - .004, y + height / 2,
                       f"{passed}/{total}", ha="center", va="center", fontsize=9)
    right.text(.005, .035, "P: polluter     V: victim (affected test)", fontsize=8.5)
    folder = ROOT / "midpoint/figures"
    folder.mkdir(exist_ok=True)
    fig.savefig(folder / "test_order.pdf", metadata={"Title": "Mechanism and measured test-order effects",
                                                     "Author": "Random Red project"})
    fig.savefig(folder / "test_order.png", dpi=240)
    plt.close(fig)
    print("Wrote vector figure from all three verified order cases")


if __name__ == "__main__":
    main()
