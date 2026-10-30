# Academic Figure Skill Asset Confirmation (verified against assets/figures/)
# (a) Concrete test sequence → no matching production asset → custom schematic
# (b) Verified pass counts → no matching production asset → direct-label count table
# Cosmetic simplification retains every displayed case and both stabilized orders.
"""Explain test-order failure with a concrete example and plain-language counts."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Academic Figure Skill Typography Baseline — COPY VERBATIM, place at TOP of script
import matplotlib as mpl
mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "Liberation Sans"],
    "font.size": 8,
    "axes.titlesize": 8,
    "axes.labelsize": 8,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "legend.fontsize": 8,
    "figure.titlesize": 9,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.linewidth": 0.6,
    "xtick.direction": "out",
    "ytick.direction": "out",
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "legend.frameon": False,
})

# Academic Figure Skill Nature/Cell/Science Color Palette -- COPY VERBATIM
CATEGORICAL = ["#2166AC", "#B2182B", "#1B7837", "#F1A340", "#762A83", "#666666"]
CATEGORICAL_EXTENDED = [
    "#2166AC", "#B2182B", "#1B7837", "#F1A340", "#762A83", "#666666",
    "#4393C3", "#D6604D", "#5AAE61", "#B35806", "#9970AB", "#999999",
]
DIVERGING   = ["#2166AC", "#F7F7F7", "#B2182B"]
SEQUENTIAL  = ["#F7FBFF", "#6BAED6", "#08306B"]
ACCENT_RED  = "#B2182B"
GREY        = "#999999"
BLACK       = "#222222"

# Academic Figure Skill Export Baseline — COPY VERBATIM
mpl.rcParams.update({
    "pdf.fonttype": 42,         # TrueType font embedding
    "svg.fonttype": "none",     # editable text in SVG
    "savefig.bbox": "tight",    # trim whitespace
    "savefig.dpi": 300,
})

def save_cns_figure(fig, filename):
    """Standard Academic Figure Skill export: vector PDF + 300dpi PNG preview."""
    fig.savefig(f"{filename}.pdf", bbox_inches="tight", dpi=300)
    fig.savefig(f"{filename}.png", bbox_inches="tight", dpi=300)


ROOT = Path(__file__).resolve().parents[1]


def main():
    data = json.loads((ROOT / "results/test_order_screening.json").read_text())
    assert data["all_checks_passed"]
    # User-requested ACM styling takes precedence over the generic CNS font baseline.
    mpl.rcParams.update({"font.family": "serif", "font.serif": ["STIXGeneral"], "font.size": 9})
    fig = plt.figure(figsize=(7.05, 2.5))
    ax = fig.add_axes([.01, .025, .98, .95])
    ax.set(xlim=(0, 7.05), ylim=(0, 2.5))
    ax.axis("off")
    # Direct labels, thin rules, and actual test identifiers replace process cards.
    for x,title,sequence,note in [
        (.04,"(a) Check before edit",[("test_contains","pass"),("test_edit","pass")],
         "The check reads the original data."),
        (3.73,"(b) Check after edit",[("test_edit","pass"),("test_contains","fail")],
         "The check reads data changed by test_edit.")]:
        ax.text(x,2.41,title,fontsize=9.5,weight="bold",va="top")
        ax.plot([x,x+3.23],[2.17,2.17],color=BLACK,linewidth=.5)
        for row,(name,outcome) in enumerate(sequence):
            y=1.98-row*.23
            ax.text(x+.06,y,f"{row+1}  {name}",family="DejaVu Sans Mono",fontsize=9,va="center")
            ax.text(x+2.83,y,outcome,fontsize=9,va="center",
                    color=ACCENT_RED if outcome=="fail" else BLACK,
                    weight="bold" if outcome=="fail" else "normal")
        ax.text(x+.06,1.48,note,fontsize=8,va="center",color="#444444")

    ax.text(.02,1.26,"(c) Passing trials / 30 trials per order",fontsize=9.5,
            weight="bold",va="top")
    centers=[.60,2.20,4.15,6.12]
    headers=["Case", "Original tests:\ncheck before edit", "Original tests:\ncheck after edit",
             "Stabilized tests:\neither order"]
    for x,label in zip(centers,headers):
        ax.text(x,1.00,label,ha="center",va="center",fontsize=8.5,linespacing=1.15)
    ax.plot([.02,7.01],[.80,.80],color=BLACK,linewidth=.5)
    labels=["Observed","ljson (2017)","ljson (2019)"]
    ids=["observed-order","ljson-empty-order","ljson-construction-order"]
    for row,(case_id,label) in enumerate(zip(ids,labels)):
        case=next(c for c in data["cases"] if c["case"]==case_id)
        natural=next(v for v in case["variants"] if v["variant"] in ("natural","natural_buggy"))
        stable=next(v for v in case["variants"] if v["variant"] in ("stabilized","stabilized_buggy"))
        # Show one stable column only when BOTH orders have identical counts.
        assert stable["victim_counts"]["passing_order"]==stable["victim_counts"]["failing_order"]
        values=[]
        for variant,order in [(natural,"passing_order"),(natural,"failing_order"),(stable,"passing_order")]:
            counts=variant["victim_counts"][order]
            assert sum(counts.values())==data["trials_per_order_variant"]==30
            values.append(f"{counts['passed']}/30")
        y=.62-row*.24
        ax.text(centers[0],y,label,ha="center",va="center",fontsize=9)
        for column,value in enumerate(values,1):
            ax.text(centers[column],y,value,ha="center",va="center",fontsize=9,
                    weight="bold" if value=="0/30" else "normal",
                    color=ACCENT_RED if value=="0/30" else BLACK)
    folder=ROOT/"midpoint/figures"
    save_cns_figure(fig,folder/"test_order")
    fig.savefig(folder/"test_order.svg",bbox_inches="tight")
    plt.close(fig)
    print("Wrote simplified order figure; all three cases and both stabilized orders retained")


if __name__=="__main__":
    main()
