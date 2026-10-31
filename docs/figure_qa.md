# Figure QA and statistics report

The current PDF uses native ACM tables in place of both figures. The notes below document the retained figure assets. The replacement order table displays all six case/order rows and the same original/stabilized counts; the workflow table preserves the implemented stages and worked repair. Tables are checked in the compiled PDF for wrapping, page fit, and reference numbering.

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
- Displayed values: check-test pass count / 30 trials for the two original test orders. One final column reports the stabilized result for either order, only after asserting that both orders have identical counts. This combines two equal cells without pooling trials or dropping an order. The buggy ljson variants are displayed; reference-fixed checks remain in the evidence and are discussed in the text.
- Each replicate starts from a fresh source copy and executes one fixed two-test order. `n=30` per cell. These are controlled contextual trials, not independent draws from a population failure probability.
- The two ljson revisions concern existing bug tasks and share one failure mechanism. Three displayed rows do not establish three independent mechanisms.
- The display uses raw counts. No mean, median, SD, SEM, confidence interval, significance test, or multiplicity adjustment is calculated or implied.
- The revised example panels list the actual ljson test sequences, mark each outcome, and briefly explain which data the check reads. It removes P/V symbols, ratio-only headings, and the duplicated stabilized columns. Explicit PASS/FAIL labels and numbers retain meaning without color. The requested ACM styling uses embedded STIX serif labels of at least 8 pt and monospace test names. The paper supplies a `\Description` for both figures.

## Pilot table (paper)

All eight paid trajectories are reported: two tasks × two test conditions × two repetitions. Resolution means passing the evaluator's restored suite and hidden issue check. Action counts include the initial test and any completion action. There is one project and one shared mechanism. No confidence interval or significance test is reported. These runs are separate from the two shorter local-model trajectories. See `docs/perplexity_pilot.md` and its offline verifier.


## Final expanded midpoint PDF

The first workflow vector figure is restored at the user's request. The second visual remains a native ACM test-order table; expanded task outcomes are also a table. The restored workflow still shows the original, identified ljson pilot example, not a claim about every expanded task.

The final report builds to seven pages in the unchanged ACM sigconf template. All seven pages were rendered and visually inspected. The engfmt code expression was rewritten into prose to remove the reported column overlap. The final build has no overfull boxes or unresolved-reference warnings. Workflow labels, captions, result rows and references fit their columns. Earlier superseded builds remain only in ignored temporary rendering files.

Evidence checks pass for the original screening, order experiment, local pilot, original paid pilot, expanded screening and expanded paid pilot. The latter reconciles 474 requests with $6.23181, checks forty pre-inference controls and the subsequent nested-test grading audit, and retains sixteen complete task pairs separately from eight budget-censored scheduled runs. The local unit/integration suite has 24 passing checks.


## October 31 results-clarity revision

The expanded result table groups all twenty tasks by project. Four output-limit terminations retain their zero grades with dagger markers; both engfmt contract-mismatch zeros carry double daggers. Budget-limited entries remain B, with interrupted/unstarted scope explained in the caption. The first workflow figure remains unchanged.

The report adds a paired ljson trace comparison, checked by `scripts/summarize_trace_example.py` and recorded with source hashes in `results/expanded_trace_example.json`. No additional model calls or intermediate hidden-test grades were generated. The existing pilot and screening verifiers pass, and all 24 local tests pass. Supporting audit, billing and earlier-pilot descriptions were shortened to keep the report at seven pages without changing the ACM template, margins or font sizes.

All seven final pages were rendered and inspected after the edits. The final build reports no overfull boxes or unresolved references. Table markers, grouped rows and the new trace paragraph are legible and remain inside their columns.


## October 31 simplification and prose review

At the user's request, a separate read-only subagent reviewed the manuscript for formulaic prose, repetition, and unnecessary administrative detail against the proposal and Humanizer guidance. This was an editorial review, not an authorship detector. A second review confirmed that the sixteen completed pairs, forced initial exposure, protocol failures, engfmt mismatch, python-fs grading correction, one run per condition, and Parso concentration remain explicit.

The paper removes exact dollar amounts and API request counts, authorization/ceiling details, metadata-key/status/category bookkeeping and its audit table, SQLite/hash/storage mechanics, and hypothetical future-run arithmetic. Those details remain in the repository's existing evidence and documentation. Captions and stiff terminology were simplified. The first workflow figure and the order and pilot-result tables remain; grading values are unchanged.

The final report is six pages in the unchanged ACM template. All six pages were rendered and inspected; there are no overfull boxes or unresolved references. The audit, expanded screening, expanded pilot, and paired-trace verifiers pass, as do all 24 local tests. No additional model inference was run.
