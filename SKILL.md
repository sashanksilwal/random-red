---
name: random-red
description: Update Random Red research artifacts, audit its pinned flaky-test data, validate its pytest outcome-noise prototype, and maintain its evidence-based experiment plan and ACM report.
---

# Random Red workflow

Use this skill for this project's report, dataset screening, prototype validation, and study design. Resolve paths relative to the repository containing this file. Read [README.md](README.md) for commands and [PLAN.md](PLAN.md) for scope, feedback, and execution gates.

## Keep the research question intact

The agent repairs a deterministic defect while encountering a separate naturally flaky test. Repairing the flaky test itself is a different task. An IDoFT record does not establish an executable environment, independent bug, reproducible flaky behavior, or an isolated stabilization patch. Record candidate exclusions and preserve test orders, interpreter/dependency pins, and actual pass/fail evidence.

## Use accountable evidence

Audit the checked-in snapshot with `scripts/audit_idoft.py`; it verifies hashes in `data/idoft/provenance.json` before writing results. Preserve raw upstream files. Treat the generated shortlist as unconfirmed; keep manual screening in a separate artifact to avoid overwriting it on regeneration. In reports, label metadata counts, local prototype checks, natural reproductions, and agent experiments separately. Do not turn planned experiments into completed findings.

Read [docs/screening.md](docs/screening.md) before extending natural cases. `screening/cases.json` pins historical task revisions and patch provenance; `screening/evidence_selection.json` selects retained runs, including revised ljson cleanup. Verify with `scripts/summarize_screening.py`. Keep a new run name for each execution and preserve failed/superseded evidence. A six-task cohort sharing three state-pollution mechanisms does not establish six independent failure mechanisms or timing/concurrency coverage.

Ordinary order protocols are in `screening/order_cases.json`. Verify their 30-trial evidence with `scripts/summarize_orders.py` before rebuilding the measured figure with `scripts/plot_order_results.py`. They cover two existing ljson bugs and a standalone Observed case; do not add them to the independent bug count.

## Validate changes at the observable boundary

Run the pytest integration checks after changing the plugin. Preserve original genuine failures, skip/xfail semantics, setup and teardown errors, selected-test scope, and replayable state across command restarts. The prototype changes successful test outcomes and emits explicit synthetic errors. It does not reproduce causal race, timing, or order mechanisms. Its configurable state path does not by itself implement agent isolation.

For experiments, use the proposed settings in [configs/study.json](configs/study.json) as draft inputs, not an implemented runner contract. Freeze model and budget details only after feasibility evidence. Existing project authorization does not automatically authorize paid model runs, course submission, or contacting teammates.

## Update the report

For prose, follow [.agents/skills/random-red-paper/SKILL.md](.agents/skills/random-red-paper/SKILL.md), which combines the original proposal voice with the pinned Humanizer workflow.

Edit `midpoint/random_red_midpoint.tex`. Keep `acmart` with `sigconf`, preserve verified author information, and meet the eight-page ceiling. Build with `scripts/build_report.py`, then render and inspect every page. Cross-check numeric claims against `results/` and citations against primary sources. Keep the proposal feedback's two issues visible: injection realism and the justification for natural-flakiness benchmark selection.

For behavior analysis, use [docs/codebook.md](docs/codebook.md). Review test edits in the context of the issue and trajectory rather than labeling every change as tampering. Keep agent-edited tests separate from trusted grading.

## Pilot evidence and spending

The local and Perplexity pilots have distinct configurations and evidence. Read `docs/local_pilot.md` and `docs/perplexity_pilot.md`, then run their summary verifiers. Do not mix their different models or budgets into one effect estimate. Preserve failed runs, controls, and request-cost records. The one-time paid authorization is $5 with a $4.50 operational ceiling; do not reset the shared ledger or treat this as authorization for future paid studies.


## Expanded cohort and separate authorization

The user later authorized a new $7 experiment for twenty bugs × two conditions × one trajectory, with a $6.50 operational ceiling. This supersedes the old cohort size for the expansion only; preserve the original $5 pilot and its ledger. Read `docs/expanded_pilot.md`, `configs/expanded_pilot.json`, and `screening/expanded_evidence_selection.json`. Run both expanded summary verifiers before changing claims. Keep the frozen driver, input hashes, raw responses, protocol failures, failed screening attempts, and declared suite exclusions. Do not silently change grading after paid inference; disclose task-contract defects and report any sensitivity analysis separately. Seven repositories and twenty task pairs do not provide twenty independent mechanisms or repeated model samples.
