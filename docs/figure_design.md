# Figure design notes

The revised figure follows the explanatory approach of two inspected ACM papers:

- [iFixFlakies, ESEC/FSE 2019](https://doi.org/10.1145/3338906.3338925): concrete examples explain a polluter/victim dependency before the repair procedure. [Author PDF](https://sites.utexas.edu/august/wp-content/uploads/sites/5034/2020/08/FSE2019.pdf).
- [Neurosymbolic Repair of Test Flakiness, ISSTA 2024](https://doi.org/10.1145/3650212.3680369): its overview connects the repair process, an example, and validation. [Author PDF](https://yangc9.github.io/files/ChenETAL24FlakyDcotor.pdf).

The project figure is original. It pairs a small mechanism diagram with a compact matrix of our measured outcomes. Unlike the earlier repeated bar panels, it makes the relevant contrast visible: reversing the same two tests changes the natural result; stabilization removes that dependence. All three checked order cases appear, without implying that the two ljson revisions are independent mechanisms.

The plot script reads `results/test_order_screening.json` and requires its verification flag and thirty trials in each displayed cell. The underlying evidence should first be checked with `scripts/summarize_orders.py`. The figure presents the buggy ljson variants; reference-fixed variants remain in the evidence.

Typography is sized for the full two-column width. The PDF has embedded TrueType fonts and vector text and shapes. Direct counts preserve meaning in grayscale; muted colors provide a secondary cue. The caption defines the controlled setting and avoids interpreting counts as an independent failure probability. A LaTeX `\Description` supplies a text alternative, following [ACM SIGACCESS figure guidance](https://www.sigaccess.org/welcome-to-sigaccess/resources/describing-figures/).

Rebuild:

```sh
MPLCONFIGDIR="$PWD/tmp/matplotlib" .venv/bin/python scripts/plot_order_results.py
python3 scripts/build_report.py
```

Inspect the embedded figure in the compiled report, as well as the standalone PNG. Reference PDFs and renderings used for inspection stay in ignored `tmp/acm_examples/`; they are not redistributed in the repository.

## Workflow figure

The user supplied the FlakyDoctor overview as a visual reference and requested a closer match after an initial draft. `scripts/plot_workflow.py` therefore uses compact blue modules, a dashed runner boundary, document symbols, numbered code/feedback callouts, and a candidate diff. It represents our actual initial-test, prompt/history, coding tools, and independent-grading sequence; it does not borrow FlakyDoctor's repair algorithm. The patch and 32-test grade are from the stabilized paid-pilot empty-table run, repetition 1. Code excerpts omit surrounding lines. Dashed callout arrows differ from solid execution arrows.

## Requested figure tools

Used [TingxiYu/academic-figure-skill](https://github.com/TingxiYu/academic-figure-skill) at commit `1df9940dd01ac939f072b12fe28d6353b79b90f9`, installed in the local Codex skills directory. Its exact typography, palette constants, and export baselines appear in the workflow script. The upstream asset scan found no packaged workflow template (`assets/figures/other/` contains only a README), so the diagram keeps custom geometry. Cosmetic refinement followed its asset/QA steps; the user's requested reference and ACM format determined layout and dimensions. The 7.05-inch canvas is for this ACM paper, rather than adopting CNS or NeurIPS document dimensions.

Also inspected [llmsresearch/paperbanana](https://github.com/llmsresearch/paperbanana) at commit `87e01fd8aba2b3bc55abbe9b8826ff73f5696797`. Applied its methodology style guide and polish checklist: pale stage colors, rounded process nodes, a dashed scope boundary, consistent flow arrows, document icons, aligned modules, and separate concrete code callouts. This is use of its design guidance, not a run of its image-generation pipeline. We retain editable vector text and code-driven geometry; no additional image-provider API or figure-generation charges were used.

Final workflow outputs: vector PDF, editable SVG, and 300 dpi PNG. See `docs/figure_qa.md` for the checks and the quantitative figure's sample definition. The full packages' source checkouts and reference PDFs remain outside the tracked project artifact in ignored temporary storage or the local skills directory.

## Figure 2 readability revision

After the user found the second figure difficult, replaced the abstract P/V diagram with actual ljson test names and the plain actions “Check shared data” and “Change shared data.” Both orders now have explicit check outcomes. The count table uses full-language column headings and combines the identical stabilized-order results into “either order,” after an equality assertion. All three case versions and all measured order outcomes remain represented. Counts still use thirty trials per order; the combined display is not a sixty-trial pooled estimate. Larger Arial labels, vector PDF/SVG, and a 300 dpi preview match the workflow figure.

The final revision replaces the rounded process cards with two numbered test sequences and their actual pass/fail outcomes. A brief note explains the data dependency below each sequence. Counts appear in a plain ruled table with one restrained failure accent. The surrounding report text now names the concrete isolated-rerun behavior instead of ending with a general statement about why failure causes matter.

The user then explicitly requested ACM styling. The final order figure overrides the generic skill's sans-serif baseline with STIX serif labels, keeps monospaced test identifiers, and uses thin black rules. The report retains the actual ACM caption and two-column template.

## Table revision and retained first figure

At the user's request, the PDF now replaces both figures with native ACM tables. The workflow table lists the implemented stages and the retained empty-table example. The order table lists each of the two exact test orders for all three case versions, with original and stabilized pass counts. Its six rows are generated directly from the verified JSON and command definitions. No orders are merged in this table. Existing figure scripts and assets are retained for later use.

The user subsequently clarified that the first workflow figure should remain. The current report restores `workflow.pdf` as Figure 1 and keeps the test-order results as a native ACM table. The expanded pilot results also use a table. The long inline engfmt code expression was rewritten to avoid crossing the column boundary; this is a manuscript layout correction, independent of the restored figure.

## December 3 layout fix

In the workflow figure, the "Coding agent" label crossed the dashed runner border. The dashed grader-to-evaluation arrow also ran through the "Random Red pilot runner" label. `scripts/plot_workflow.py` now makes the runner boundary 0.1 inch taller, places its label just below the border, and starts that arrow farther right. Content, colors, fonts and the 7.05-inch canvas are unchanged. The figure was regenerated with the pinned matplotlib 3.10.8 and checked in the PNG and the compiled report.
