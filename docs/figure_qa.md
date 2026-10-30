# Figure QA and statistics report

## Workflow figure

Core message: the coding agent receives fallible repository feedback, while final resolution is checked separately using restored trusted tests. The annotated empty-table example connects actual task code and a candidate patch to the implemented runner. Its passing grade is one explicitly identified trajectory, not an aggregate success claim. The nearby paid-pilot table includes all eight trajectories.

Target: ACM two-column report, approximately 7.05-inch drawing canvas. Master: vector PDF; additional editable-text SVG and 300 dpi PNG. Fonts: embedded Arial for labels, embedded monospace for code. Smallest specified text is 6.1 pt. Numeric counts, diff signs, and explicit PASS/FAIL labels retain meaning without color. A check-mark font warning was fixed by drawing the document check as vector lines.

Four-pass review using academic-figure-skill:

1. **Anti-patterns:** no default palette, rainbow, raster-only master, or internal data legend. The upstream checker reports one palette failure because it searches the literal string `DIVERGING = [` while its own verbatim baseline uses `DIVERGING   = [`. The required palette values are present unchanged. It also warns about a legend although this schematic has no legend object; labels are direct. These are manual dispositions of checker findings, not hidden passes.
2. **Code/export:** baseline blocks, asset confirmation, font size floor, thin strokes, vector and 300 dpi exports checked. ACM dimensions take precedence over the skill's generic CNS specifications. No workflow production asset was packaged; the custom layout preserves the user-supplied reference structure.
3. **Meaning/data:** solid arrows represent execution; dashed arrows link context callouts. The agent's tool loop is separate from grading. The grader receives production files only and does not return hidden-test feedback to the agent. Source and patch excerpts omit surrounding lines. The patch and 32-pass grade match the retained stabilized paid-pilot empty-table run, repetition 1.
4. **Rendering:** inspect PNG and embedded PDF for clipping, legible source text, consistent strokes, arrow endpoints, and embedded fonts. The final master is regenerated from code, not from a screenshot. PaperBanana's style and polish guidance informed the pale stage fills, grid alignment, document symbols, rounded modules, and code callouts. Its image-generation pipeline was not run.

Raw automated findings are retained in `results/figure_qa.json`. The workflow has no inferential statistical panel: its one grade is a worked example. No error bars, hypothesis test, or multiple-comparison correction applies.

## Order-effect figure

- Source: all three cases in verified `results/test_order_screening.json`; no cases or trials dropped.
- Displayed values: victim-test pass count / total trials in each natural/stabilized and victim-first/polluter-first cell. The buggy ljson variants are displayed; reference-fixed checks remain in the evidence and are discussed in the text.
- Each replicate starts from a fresh source copy and executes one fixed two-test order. `n=30` per cell. These are controlled contextual trials, not independent draws from a population failure probability.
- The two ljson revisions concern existing bug tasks and share one failure mechanism. Three displayed rows do not establish three independent mechanisms.
- The display uses raw counts. No mean, median, SD, SEM, confidence interval, significance test, or multiplicity adjustment is calculated or implied.
- Direct labels and numeric counts make the pale color fills redundant. The mechanism panel defines polluter and victim. The paper supplies a `\Description` for both figures.

## Pilot table (paper)

All eight paid trajectories are reported: two tasks × two test conditions × two repetitions. Resolution means passing the evaluator's restored suite and hidden issue check. Action counts include the initial test and any completion action. There is one project and one shared mechanism. No confidence interval or significance test is reported. These runs are separate from the two shorter local-model trajectories. See `docs/perplexity_pilot.md` and its offline verifier.
