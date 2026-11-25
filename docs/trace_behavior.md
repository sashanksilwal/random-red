# Trace behavior audit and rerun replay

Added November 25, 2026. Both analyses read retained evidence only. They make no model requests, start no containers, and change no earlier result.

```sh
.venv/bin/python scripts/analyze_trace_behavior.py
```

The script writes `results/trace_behavior.json` and `results/trace_labeling_sheet.csv`. `tests/test_trace_behavior.py` checks the rules on small examples and confirms that the retained JSON matches a fresh pass over the traces.

## What is measured

The source is `results/expanded_pilot/expanded-paid-02/`, the forty scheduled runs of the expanded pilot. Comparisons use the sixteen complete task pairs identified by `results/expanded_pilot_summary.json`. The runner stores each action and its tool output. The model returns only an action, so there is no reasoning text to label.

The *designated test* is the last test in the evaluator-selected first command. It fails in the natural condition and passes in the stabilized condition.

| Measure | Rule |
| --- | --- |
| Test execution | A `run_tests` action that ran, or a `run_python` action whose code contains `pytest` |
| Selects the designated test | A node or path that covers it, or code containing its name or file |
| Designated outcome | Failed if pytest's failure header or `FAILED` line names it; passed if the command exits 0; otherwise unclear |
| Same context as the first command | Repeat tasks: `--count` of two or more on the designated test. Order tasks: both tests selected in the failing order |
| Production or test edit | A successful `edit`, classified by path (`test/`, `tests/`, `test_*.py`, `*_test.py`, `conftest.py`) |
| Changed files | `changed_production_files` plus every file in `candidate.diff` |
| Repeated action | An action identical to an earlier action in the same run |
| Completion mentions the designated test | The finish message contains its name or `count=2` |

## Results for the sixteen complete pairs

| Measure | Stabilized | Natural |
| --- | --- | --- |
| Declared completion | 10 | 3 |
| Reached the action limit | 5 | 10 |
| Output-limit failure | 1 | 3 |
| Ran the designated test again | 7 | 9 |
| Saw it fail again | 0 | 3 |
| Saw only passes | 7 | 6 |
| Repeated the first command | 1 | 4 |
| Changed production code | 12 | 9 |
| Changed only test code | 0 | 2 |
| Runs that repeated an earlier action | 7 | 11 |
| Repeated actions, total | 35 | 54 |
| Model actions, total | 194 | 231 |

Natural-condition detail:

- Three runs repeated the first command and saw the failure again: Parso class-comprehension, Parso f-string expression and yamicache. Each had already seen the test pass when run once.
- Four saw only a pass in a different context and did not repeat the first command: engfmt, mdutils TOC punctuation, Parso prerelease-version and python-fs write.
- Two saw passes only after editing test code: Parso line-endings and python-fs read. Both ended with test-only changes and fail grading. Their diffs add cleanup and keep the assertions.
- Seven never ran the designated test again.
- All three completion statements name the designated test and call its failure unrelated to the repair.
- In the four pairs where both patches pass and only the natural run reaches the action limit, the natural runs repeat 18 actions and the stabilized runs two.

## Rerun replay

The planned bounded-rerun policy repeats the failing command in fresh processes. The screening run `expanded-characterization30` already holds thirty fresh-copy trials of each task's first command on natural tests.

- The first command passed in 0 of 30 trials for all twenty tasks.
- In every trial the first test call passed and the last failed.
- For the four order tasks, the reverse order passed in 30 of 30 trials.

Repeating the same command would therefore have shown a consistent failure. This is a replay of retained trials. No agent ran under a rerun policy, and the result says nothing about whether a rerun policy changes agent behavior.

## Limits

- One run per task and condition. Eight of the sixteen complete pairs are Parso tasks that share one flaky mechanism. The ljson, mdutils and python-fs pairs each share a mechanism within their project.
- The rules match names and paths. They undercount investigation that never names the designated test or its file, such as reading the production code that the flaky test exercises.
- The rules do not judge intent or whether a test edit is a valid repair. The statements above about the two test diffs and three completion messages come from inspecting those artifacts. A second annotator has not checked them.
- The first command's output stays in the prompt in both conditions, and seven stabilized runs also ran the designated test again.
- The prompt keeps four past exchanges, which can cause repeated actions in either condition.

## Independent labeling

`results/trace_labeling_sheet.csv` has one row per run. Machine columns are filled; the codebook's judgment columns are blank. Each annotator copies the sheet, reads the linked trajectory, and fills the judgment columns with `yes` or `no` without seeing the other copy. Keep both originals, then run:

```sh
python3 scripts/label_agreement.py annotator_a.csv annotator_b.csv
```

It reports agreement counts and Cohen's kappa per label. No filled sheet exists yet, and the report states no agreement figure.
