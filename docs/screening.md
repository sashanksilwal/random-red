# Natural-flakiness screening

Completed October 30, 2026. This is benchmark feasibility work; no coding-agent trajectories or agent performance results have been collected.

## What is verified

Four recorded IDoFT cases reproduce in a pinned Python 3.9 Linux container:

| Project | Recorded test | State causing the next execution to fail |
| --- | --- | --- |
| Parso | `test_permission_error` | The parser cache suppresses the expected second warning. |
| Observed | `TestBasics.test_discard` | A class-level callback buffer retains the first result. |
| ljson | `test_unique_check` | Shared data retains an inserted row, violating uniqueness on repetition. |
| python-fs | `test_mkdir` | The directory made by the first execution remains. |

Thirty trials per natural/stabilized variant each start from a fresh source copy. A trial runs the test twice **inside the same pytest process**, using pytest-repeat. Every recorded natural trial is pass/fail; every stabilized trial is pass/pass. No failure injection plugin is loaded.

These are non-idempotent-outcome (NIO) failures. The repeated sequence deliberately changes execution history while holding repository code fixed. Its two outcomes are correlated; this does not estimate a natural 50% independent failure probability. Fresh-process reruns may reset in-memory state and therefore answer a different question.

## Six historical production-bug pairings

The production defects already exist in real historical revisions. They are not created by reversing patches or inserting mutations. Each historical revision is independently checked for the known flakiness; reproducing a later IDoFT revision alone is insufficient.

| ID | Deterministic defect | Reference source | Broader reference-fixed suite |
| --- | --- | --- | --- |
| `parso-keyword-only` | Incorrect error for required keyword-only parameters after defaults | [Parso PR 173](https://github.com/davidhalter/parso/pull/173) | 1,321 passed, including configured doctests |
| `parso-nonlocal` | Incorrect nonlocal binding error for an outer function parameter | [Parso PR 176](https://github.com/davidhalter/parso/pull/176) | 1,321 passed, including configured doctests |
| `ljson-empty` | Empty slapdash table fails to construct | [Commit 5ace3f57d6e8](https://github.com/daknuett/ljson/commit/5ace3f57d6e806b18059df5dd1ff19ab5beaab81) | 32 passed |
| `ljson-construction` | Concrete slapdash table remains abstract | [Commit deee2814d1ef](https://github.com/daknuett/ljson/commit/deee2814d1ef28c5e07da095afa9742c8df0c60a) | 34 passed |
| `python-fs-read` | Python 3 read attempts to decode already-decoded text | [Commit af40fafc55ef](https://github.com/chaosmail/python-fs/commit/af40fafc55ef9c19753af21d99f5f980e92e8d50) | 31 passed |
| `python-fs-write` | Requested encoding is calculated but ignored | [Commit b754b8723b7b](https://github.com/chaosmail/python-fs/commit/b754b8723b7ba21bbb883c9e125a3239d3bdef37), isolated write hunk | 33 passed |

Both tasks in each project share a natural flaky mechanism. The older python-fs task revisions use the documented `test_touch_on_new_file` failure, also covered by the [same upstream fix PR](https://github.com/chaosmail/python-fs/pull/9); the mkdir test was introduced later. Other stabilization sources are [Parso PR 195](https://github.com/davidhalter/parso/pull/195), [Observed PR 24](https://github.com/DanielSank/observed/pull/24), and [ljson PR 4](https://github.com/daknuett/ljson/pull/4). Exact revisions and adaptation notes are in `screening/cases.json`.

For every pair, thirty trials of all four patch combinations satisfy:

| Production code | Natural test state | Stabilized test state |
| --- | --- | --- |
| Buggy | Bug regression fails; flaky sequence is pass/fail | Bug regression still fails; flaky sequence becomes pass/pass |
| Reference-fixed | Bug regression passes; flaky sequence remains pass/fail | Bug regression passes; flaky sequence becomes pass/pass |

Flake checks and issue checks run in separate fresh-copy subprocesses during characterization. Regression checks are project-authored from the documented upstream fixes and intended semantics. They are not independent semantic ground truth and are not yet hidden behind a production agent evaluator. The selected targeted evidence contains 1,680 pytest subprocesses; this is not an agent-run count.

## Broader checks and retained failures

Initial broader ljson suites found a second state leak: `test_edit` shallow-copied a list but modified its nested dictionaries, causing `test_contains` to fail. They also required a `benchmark` fixture. These initial failures remain under `results/screening/fullsuite1/`.

The revised ljson stabilization deep-copies shared test data and nested header modifiers. It preserves all original assertions. We did not adopt the upstream hunk relaxing `test_contains` to accept either capitalization. The revised patch passed thirty-trial separation checks using the original targeted image. For broader ljson checks, a separate pinned profile supplies pytest-benchmark and runs benchmark bodies once using `--benchmark-disable`; no performance measurement is claimed. The final 32/34-test suites pass. Broader suites are single runs, so their success does not prove absence of rare flakiness.

Parso's initial broad unit-test discovery passed 1,319 tests per task with configured addopts cleared. We then reran with its normal addopts, including doctests: 1,321 passed per task. Both results are retained. python-fs's complete discovered suites passed 31 and 33 tests.

## Reproduce

Run these commands from the repository root with Python 3.12 or newer, Git, patch, and a working Docker engine. Source retrieval needs network access if the clone is absent. Test containers run without networking and with read-only root filesystems and source mounts; each subprocess receives a fresh writable source copy. They have no access to host credentials.

```sh
docker build -t random-red-screening:py39 screening
python3 scripts/run_screening.py --trials 30 --workers 4 --run-name my-screening
```

The current registry uses the revised ljson stabilization. This fresh run reproduces the selected targeted conditions in one run, without depending on the earlier superseded cleanup.

For broader discovery, including ljson's required benchmark fixture:

```sh
docker build -f screening/Dockerfile.benchmark -t random-red-screening:py39-benchmark screening
python3 scripts/run_screening.py --mode full-suite --trials 1 --workers 2 \
  --image random-red-screening:py39-benchmark --benchmark --run-name my-broader-checks
```

The benchmark plugin executes benchmark bodies once. Performance measurements are disabled. The retained final Parso/python-fs broader checks used the simpler original image; installed packages and image IDs are recorded per run. Freeze a uniform appropriate environment per task before the actual agent experiment.

Run names are immutable: use a new name for a new execution. Raw third-party repositories and prepared copies remain ignored under `tmp/screening/`. The checked-in artifacts are manifests, patches, authored regression checks, outcomes, and compressed full output.

Verify the existing checked-in evidence offline:

```sh
python3 scripts/summarize_screening.py
```

`screening/evidence_selection.json` explicitly selects original natural runs, revised ljson stabilization runs, and the final broader checks. The verifier checks compressed evidence hashes, patch hashes, regression hashes, selected patches, revision identity, completeness, and pass/fail order. Read `results/cohort_screening.json` for the machine-readable result. It intentionally leaves `agent_ready` false: model setup, protected grading, command mediation, agent-visible prompts, and reference-solution isolation still require implementation.

## Scope and remaining coverage

The original twelve-project queue remains unchanged. Four projects have executable reproductions; the remaining eight are not counted as executed. Observed's failure is reproduced but has no selected independent production-bug task. The six paired tasks cover three projects, with two tasks per project and shared mechanisms. This sample establishes a reproducible starting cohort, not population prevalence or general robustness. Timing and concurrency failures still require additional cases.

## Ordinary test-order experiment

We also swapped two distinct upstream tests using ordinary pytest commands, with neither pytest-repeat nor failure injection. In Observed, `test_discard` pollutes the buffer used by `test_callbacks`. In ljson, `test_edit` modifies dictionaries later inspected by `test_contains`. The passing order runs the affected test first; the failing order runs its polluter first.

Across 30 trials per order and variant, the affected test always passes when first and always fails after its polluter in the natural version. Both orders pass after stabilization. The ljson checks cover both historical task revisions and all four production/stabilization combinations. The production repairs preserve the order failure and stabilization leaves the production checks failing. These are alternate protocols for the two existing bugs, not extra independent tasks.

The experiment records 840 pytest commands separately from the original 1,680. Manifests, raw output, commands, and hashes are in `results/screening/test-order30/`; plot-ready verified counts are in `results/test_order_screening.json`. The paper's figure uses Observed and the 2017 ljson revision before the production repair.

```sh
python3 scripts/run_screening.py --manifest screening/order_cases.json --mode order \
  --trials 30 --workers 4 --run-name my-order-checks
python3 scripts/summarize_orders.py
.venv/bin/python -m pip install -r requirements-figures.txt
.venv/bin/python scripts/plot_order_results.py
```

The verification command checks the retained `test-order30` evidence. New run names preserve new results without replacing it. Before agent runs, choose the intended protocol per task and record command, order, and state lifetime. A fresh isolated command may remove a polluter and therefore answer a different question from the original suite.
