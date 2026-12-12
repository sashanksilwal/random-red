# Random Red 25-case benchmark

The benchmark manifest contains the original 20 historical defects and five new challenge cases. The new tasks cover Parso, Freezegun, and ljson. Difficulty is based on the reasoning required by each repair. Relative difficulty still needs to be measured with agent runs.

| Case | Required repair | Reference-fixed broader suite |
| --- | --- | ---: |
| Parso assignment expressions | Apply different syntax rules to sets, dictionary keys, subscripts, and slices across Python 3.9 and 3.10 | 1,235 passed |
| Parso `with` bindings | Map attributes, indexed targets, and nested unpacking to the correct context expression in a multi-item `with` | 1,213 passed |
| Freezegun event-loop clock | Keep asyncio scheduling on a real clock while freezing application wall time, then restore the original loop clock | 118 passed, 3 skipped |
| Freezegun local timestamps | Keep frozen wall time and Unix timestamps consistent under a non-UTC host timezone while preserving explicit timezone conversions | 102 passed, 4 skipped |
| ljson disk iteration | Stop both disk iterators after trailing whitespace, restore stream position, and allow another traversal | 33 passed |

Each task starts at the parent of a historical production fix. Its manifest identifies the upstream commit, the production-only reference patch, the unrelated flaky test, and the test-only cleanup. Hidden regression checks are kept outside the agent checkout. These five additions reuse three established flaky mechanisms across the three projects.

All five cases passed 30 trials for each of the four production and test-state combinations. The natural test passed on its first in-process invocation and failed on its second, with or without the reference repair. Both invocations passed after test stabilization. Bug checks failed before the repair and passed afterward under either test state. The agent grader independently accepted each reference repair and rejected each original defect. It also verified the expected first-command result and the fail-again/pass-alone rerun sequence. This totals 1,200 targeted pytest commands, alongside broader-suite and grader checks.

The first feasibility pass stopped on a historical patch mismatch. The second surfaced a Parso contract mismatch. The upstream fix allows unparenthesized index assignment expressions starting in Python 3.10, so the final contract and regression preserve their rejection in Python 3.9. Both feasibility records are retained. `screening/challenge_evidence_selection.json` points to the final evidence.

The ongoing Qwen batch and archived Sonnet analyses use their original manifests and schedules. The five challenge cases have benchmark validation results. Agent repair outcomes for these additions require a separate batch.

```sh
.venv/bin/python scripts/summarize_challenge_screening.py
```

The verifier regenerates `screening/benchmark25.json` and `results/challenge_screening_summary.json`. To reproduce the targeted and broader screening under new evidence names, use the existing harness.

```sh
.venv/bin/python scripts/run_screening.py --manifest screening/challenge_candidates.json \
  --run-name challenge-characterization-new --image random-red-screening:expanded --trials 30
.venv/bin/python scripts/run_screening.py --manifest screening/challenge_candidates.json \
  --run-name challenge-broad-new --image random-red-screening:expanded --mode full-suite --benchmark --trials 1
```
