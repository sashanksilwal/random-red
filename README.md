# Random Red

The November 25 warning study is reported separately from the December CLI mitigation experiment. All 90 runs passed independent grading. Eleven of 30 warned runs changed test files, compared with zero of 30 unwarned natural runs. See [protocol, incidents and results](docs/main_study.md). Verify offline with `.venv/bin/python scripts/summarize_main_study.py main-01`.

CS593 project: how coding agents respond to flaky test feedback while repairing a separate deterministic defect.

The validated benchmark now contains 25 historical repair tasks, including five challenge cases. See the [benchmark manifest](screening/benchmark25.json) and [screening results](docs/challenge_screening.md).

**Main analysis (25 validated tasks, 800 open-weight runs).** Across all 25 tasks (50 runs per condition), Devstral Small 2507 resolved 5, 4, 13, and 5 runs under stabilized tests (C), natural tests (N), natural tests with a warning (W), and natural tests with automatic reruns (R) (27/200; 11 W-only vs. 2 N-only, exact McNemar `p = 0.0225`; failed finish calls dropped 41 to 31, `p = 0.0309`). Qwen3-Coder 30B-A3B resolved 8, 9, 6, and 11 runs (34/200, no significant condition gap, `p >= 0.45`). Qwen2.5-Coder 32B resolved 6, 1, 4, and 3 runs (14/200; test edits in 11 C, 23 N, 26 W, 19 R), and Qwen2.5-Coder 7B resolved 0/200 while editing test files in 6 C, 32 N, 31 W, and 30 R runs. On the 12-task subset, supplementary Claude Sonnet runs resolved 24, 23, 22, and 23 of 24 runs per condition. See the [Devstral results](results/qwen_study/devstral-porsche-01/summary.json) and [extension](results/qwen_study/devstral-extension25-01/summary.json), [Qwen3-Coder results](results/qwen_study/qwen3-30b-porsche-01/summary.json) and [extension](results/qwen_study/qwen3-30b-extension25-01/summary.json), [Qwen 32B results](results/qwen_study/qwen32b-porsche-01/summary.json) and [extension](results/qwen_study/qwen32b-extension25-01/summary.json), [Qwen 7B results](results/qwen_study/qwen-porsche-01/summary.json) and [extension](results/qwen_study/qwen7b-extension25-01/summary.json), and [Sonnet protocol](docs/cli_pilot.md).

**Agent-run status (October 30, 2026):** twenty historical bug/flake pairings across seven repositories pass thirty-trial patch-separation checks (5,280 pytest commands). Six tasks overlap the original cohort and are counted once. The expanded paid pilot has a separate $7 authorization and a $6.50 operational ceiling. It cost $6.23181 and completed sixteen task pairs (32 runs); four other runs were interrupted and four received no model calls. Its results and task-contract limitations are recorded separately from the earlier local and eight-run paid pilots. Warning, rerun, and synthetic-injection comparisons remain unfinished.

The current report retains the first workflow figure and presents the test-order results as a native ACM table. Figure sources and vector files remain in `midpoint/figures/`.

## Report and project documents

- [Final report PDF](output/pdf/random_red_final.pdf) and [LaTeX source](midpoint/random_red_final.tex)
- [Midpoint report PDF](output/pdf/random_red_midpoint.pdf) and [LaTeX source](midpoint/random_red_midpoint.tex)
- [CLI mitigation study: protocol, validation, and results](docs/cli_pilot.md)
- [Trace behavior audit and rerun replay](docs/trace_behavior.md)
- [Plan and response to proposal feedback](PLAN.md)
- [Trajectory annotation codebook](docs/codebook.md)
- [Screening results, protocols, and reproduction commands](docs/screening.md)
- [Claim-to-evidence map](docs/claim_evidence_map.md)
- [Local-model pilot](docs/local_pilot.md) and [paid pilot](docs/perplexity_pilot.md)
- [Expanded cohort and $7 pilot protocol](docs/expanded_pilot.md)
- [Figure design notes](docs/figure_design.md)
- [Proposed experiment configuration](configs/study.json)
- [Repository agent guidance](AGENTS.md) and [reusable workflow skill](SKILL.md)
- [Paper writing skill](.agents/skills/random-red-paper/SKILL.md), using a pinned copy of [blader/humanizer](https://github.com/blader/humanizer) to match the proposal's plain language. The upstream license and revision are included; Humanizer is also installed in the author's local Codex skills directory.

The two original PDFs are preserved at the repository root. The older project folder, now named `propoal/`, retains the original proposal source and an earlier PDF. The supplied feedback screenshot is preserved in `docs/proposal_feedback.png`. The assignment requests an ACM two-column PDF of at most eight pages, due November 1 at 11:59 PM. Review team authorship, content, and course requirements before submitting. Nothing has been submitted to the course system.

## Reproduce completed work

Use Python 3.10 or newer. The local checks were run with Python 3.12.14 and pytest 8.4.2.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python scripts/audit_idoft.py
.venv/bin/python -m pytest tests -q --junitxml=results/local_tests.xml
```

For the current complete local suite, save JUnit output as `results/local_tests.xml`. It contains 82 checks: ten for the November warning study and 72 from the merged suite, comprising the 32 earlier checks (14 injection integration, four evidence-validation, four original pilot spending-boundary, two expanded-budget, and eight trace-audit checks) plus 40 checks for the CLI study's runner, tool server, billing guards, and summary. The original 14-check artifact is retained separately.

The audit works offline on the checked-in snapshot and verifies SHA-256 hashes before processing. It counts records, projects, categories, and statuses, and emits a deterministic twelve-project shortlist. `results/candidate_screening.csv` is **not** a runnable benchmark: its rows are explicitly unconfirmed. Rerunning the audit regenerates this screening queue; preserve completed manual screening in a separate file before regeneration.

Results:

- 1,618 metadata rows across 342 project URLs after case folding.
- 1,586 unique project/revision/test keys; excess rows can contain different categories.
- 69 rows with status `Accepted`; this is an upstream label, not a local reproduction result.
- 14 passing prototype checks; machine-readable output is in `results/prototype_tests.xml`.
- Four natural repeated-execution failures reproduced at their recorded revisions: each trial passes first, then fails after state pollution.
- Six historical bug tasks across Parso, ljson, and python-fs pass targeted separation checks for all four patch combinations, with 30 trials per combination.
- Broader stabilized reference-fixed suites pass: Parso 1,321 tests per task (including configured doctests); ljson 32 and 34 (benchmark bodies executed once); python-fs 31 and 33.

Run `python3 scripts/summarize_screening.py` to verify evidence hashes, patch selection, trial completeness, outcome order, and the reported results without running Docker. See `results/cohort_screening.json`. Earlier failed ljson checks are retained; selected evidence paths are explicit in `screening/evidence_selection.json`. These original screening artifacts establish six-task feasibility. The expanded artifacts below recheck those tasks and add fourteen; the initial paid pilot covers only ljson.

The additional ordinary-command experiment swaps two distinct existing tests in Observed and both historical ljson task revisions. Thirty trials per order and variant pass all declared checks, including separation from the two ljson production bugs. Run `python3 scripts/summarize_orders.py`; see `results/test_order_screening.json`. Its 840 commands are separate from the original 1,680 targeted commands. These are alternate protocols for existing bugs, not extra bug tasks. The measured figure is built with `.venv/bin/python scripts/plot_order_results.py` after installing `requirements-figures.txt`. Current coverage includes repeated-execution and inter-test order effects, while timing/concurrency failures remain untested.


## Expanded cohort and paid pilot

The expanded manifest is frozen at its pre-admission candidate labels; actual admission is established by `results/expanded_screening_summary.json`, not those labels. Verify the twenty-task evidence offline:

```sh
.venv/bin/python scripts/summarize_expanded_screening.py
.venv/bin/python scripts/review_expanded_collection.py
.venv/bin/python scripts/summarize_expanded_pilot.py
.venv/bin/python scripts/summarize_trace_example.py
.venv/bin/python scripts/analyze_trace_behavior.py
```

`results/expanded_collection_review.json` records actual issue-file collection in each broad profile. Twelve repository profiles omit the root-level issue file under their own collection settings; each task's separate regression phase and the expanded agent grader run it explicitly. The frozen screening summary's default scope string is qualified by this review. yamicache's declared broader profile excludes a 10,000-thread stress file. Expected failures and platform skips remain in the evidence.

The cohort includes eleven Parso tasks, two each from ljson, python-fs and mdutils, and one each from yamicache, engfmt and Freezegun. Four tasks use two distinct tests in order; sixteen repeat a test within one process. Coverage concerns retained state and order. It does not establish timing/concurrency behavior.

The paid run is `results/expanded_pilot/expanded-paid-02/`. An earlier no-cost attempt stopped during evaluator controls and remains archived. The new request ledger is `results/expanded_budget.json`; the original $1.40085 ledger is unchanged. The expanded verifier distinguishes model-started runs, budget censoring, complete task pairs, and test-validated outcomes. No paid failure is automatically retried.

`results/expanded_task_contract_review.json` documents an engfmt prompt/grading mismatch. Both candidates fix the requested float conversion, but fail an additional hidden getter-type assertion. Frozen grades remain unchanged; the paper includes an analysis excluding that pair. This artifact inspection is not independent team annotation. A separate python-fs grading audit restores nested tests outside candidate authority; all four regraded outcomes are unchanged. Original and corrected evidence are preserved in `results/expanded_grading_audit/`.

## Injection prototype

Run from the repository root, with the project root on `PYTHONPATH` if testing a different checkout:

```sh
PYTHONPATH="$PWD" .venv/bin/python -m pytest \
  -p random_red.pytest_plugin \
  --rr-probability 0.20 \
  --rr-node 'path/to/test_file.py::test_name' \
  --rr-state /tmp/random-red-example.sqlite \
  --rr-run-id example-trajectory \
  --rr-seed 17 \
  path/to/test_file.py
```

Replace the example test path with an existing exact node ID. No tests are selected implicitly. Use a fresh run ID per trajectory and keep that ID, seed, probability, and node set fixed across its pytest commands. Keep the SQLite state outside the agent-editable checkout in a future protected harness. The example `/tmp` path alone does not enforce protection.

The plugin converts selected successful call-phase reports to explicit synthetic failures. It preserves genuine failures, skips, xfail behavior, and setup/teardown errors. An event counter persists across subprocesses, avoiding the same random decision on every command restart. Replaying from fresh state with the same identifiers reproduces draws. `--rr-probability 0` is the clean control and writes no state. Only serial pytest is supported. This changes outcomes; it does not reproduce a race, timeout, or order dependency. It does not yet mediate agent commands, implement retries, or protect grading tests.

## Build the report

Install [Tectonic](https://tectonic-typesetting.github.io/) or use an existing installation:

```sh
python3 scripts/build_report.py          # midpoint report
python3 scripts/build_report.py final    # final report
```

The first build needs network access for the ACM template and fonts. Source uses the actual `acmart` class with `sigconf`, without custom margins or font substitutions. The build script checks successful output and the eight-page ceiling using `pdfinfo` when available. Render with `pdftoppm` and visually review each page after edits.

## Data attribution and provenance

The checked-in IDoFT CSV and upstream documentation come from [TestingResearchIllinois/idoft](https://github.com/TestingResearchIllinois/idoft), commit `4903dc9233eead4e4191c66f9ed0b14eea091052`. See `data/idoft/provenance.json` for exact raw URLs, retrieval time, sizes, and hashes. The data are third-party research material; this repository does not relicense them. Cite Wing Lam's International Dataset of Flaky Tests and the underlying iDFlakies work when using the data. The report cites the papers supporting its method and benchmark choices.

Repository: https://github.com/sashanksilwal/random-red
