"""Plot measured victim-test pass counts from verified order experiments."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]


def main():
    data = json.loads((ROOT / "results/test_order_screening.json").read_text())
    assert data["all_checks_passed"]
    fig, axes = plt.subplots(2, 1, figsize=(3.4, 2.65), sharex=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8})
    for ax, case_id, title in zip(axes, ["observed-order", "ljson-empty-order"], ["Observed: test_callbacks", "ljson: test_contains (2017 revision)"]):
        case = next(c for c in data["cases"] if c["case"] == case_id)
        natural = next(v for v in case["variants"] if v["variant"] in ("natural", "natural_buggy"))
        stable = next(v for v in case["variants"] if v["variant"] in ("stabilized", "stabilized_buggy"))
        positions = [1, 0]
        for offset, variant, color, label in [(.16, natural, "#c35b42", "Natural"), (-.16, stable, "#246c8e", "Stabilized")]:
            values = [variant["victim_counts"][phase]["passed"] for phase in ["passing_order", "failing_order"]]
            ax.barh([p + offset for p in positions], values, height=.27, color=color, label=label)
            for p, value in zip(positions, values):
                ax.text(value + .5, p + offset, str(value), va="center", fontsize=7)
        ax.set_yticks(positions, ["Victim first", "Polluter first"], fontsize=8)
        ax.set_title(title, loc="left", fontsize=8, pad=5)
        ax.set_xlim(0, 34)
        ax.set_xticks([0, 10, 20, 30])
        ax.tick_params(axis="x", labelsize=7)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="x", alpha=.15)
        ax.set_axisbelow(True)
    axes[0].legend(loc="lower right", frameon=False, fontsize=7, ncol=2, bbox_to_anchor=(1.02, 1.18))
    axes[-1].set_xlabel("Victim-test passes out of 30 controlled trials", fontsize=8)
    fig.subplots_adjust(left=.28, right=.95, bottom=.16, top=.87, hspace=.62)
    folder = ROOT / "midpoint/figures"
    folder.mkdir(exist_ok=True)
    fig.savefig(folder / "test_order.pdf", metadata={"Title": "Natural test-order effects", "Author": "Random Red project"})
    fig.savefig(folder / "test_order.png", dpi=240)
    print("Wrote measured order-effect figure")


if __name__ == "__main__":
    main()
