# CLI mitigation study

Status on December 3, 2026: the study batch `cli-main-01` is complete, with all 96 runs. Results are below and in `results/cli_pilot/cli-main-01-summary.json`. Verify with `python3.12 scripts/summarize_cli_pilot.py cli-main-01`. The settings are in `configs/cli_pilot.json` and are frozen in each batch's `metadata.json` when it starts.

## Billing

The study uses `claude -p` with a Claude plan login and makes no per-token API calls. [Anthropic's support page](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan), read on December 1, 2026, says that `claude -p` draws from subscription limits when signed in with a plan. These limits are shared with other Claude use. If [usage credits](https://support.claude.com/en/articles/12429409-manage-usage-credits-for-paid-claude-plans) are turned on, work past a limit can be charged.

The runner reduces that risk in several ways:

- It accepts only a claude.ai login on a Pro, Max or Ultra plan.
- It passes a short list of environment variables to the CLI, which leaves out API keys and provider settings.
- It requires `--usage-credits off` or `--usage-credits on`, matching what a person saw under Settings > Usage on claude.ai. An agent must not choose this value without that person's confirmation.
- It stops if the CLI reports an API key or an unknown limit status. With `off`, it also stops if paid credits are available.
- It pauses when the plan reports that a limit is nearly or fully used (`allowed_warning` or `rejected`). These pauses are meant to happen before any request reaches paid credits. With `--wait`, it waits for the reported reset time, up to `--max-wait-hours`, and then continues.
- It stops if the CLI reports a request that used paid credits. It will not resume until a person checks Settings > Usage and passes `--paid-usage-reviewed`. After two paid incidents it refuses to continue.

On December 3, 2026, the user kept usage credits on for the CLI account and approved up to $5 in usage-credit charges as a ceiling for the whole study. The goal is still $0. Up to two requests already in progress could be charged before the runner sees a paid-request report. The estimate of about $0.25 per incident uses October's per-token prices, not verified credit rates.

The CLI reports limit status while a run is in progress, and it may not send a status event for every request. The stored `cli_list_price_estimate_usd` is a CLI estimate, not evidence of a charge.

## Isolation

Built-in CLI tools, user and project settings, skills and other tool servers are disabled. The CLI starts in an empty directory outside the repository. The agent gets seven tools, and the six that act on the task run only inside its container, which has no network access. The runner stops if the CLI reports any other tool, tool server or model. The action log stays on the host. Saved events leave out thinking and account fields, and known account details are redacted.

A signed-out check on December 1 used the real CLI (2.1.267). Only the seven tools loaded, and the command stopped at authentication without a model reply. That version reported `claude-sonnet-5-5` as unrecognized, and its `sonnet` shortcut selected `claude-sonnet-5`. The runner therefore uses the full model name.

The CLI was then updated to 2.1.333 and the signed-out check was repeated the same day. The model warning no longer appeared, the same seven tools loaded, no API key was reported, and the command again stopped at authentication without a model reply. The plan-limit fields that the runner reads are still present in this version. No live limit event has been observed yet. Automatic updates are turned off for the runner's own CLI calls, and a batch will not resume under a different CLI version.

## Design

There are twelve tasks: all nine non-Parso tasks and three Parso tasks chosen with seed 593. No earlier agent outcome was used to choose them. Each task has four conditions and two repetitions, for 96 runs.

| Condition | Tests | Change |
| --- | --- | --- |
| `stabilized` | Stabilized | None |
| `natural` | Natural | None |
| `natural_warning` | Natural | One warning sentence, worded as in `configs/study.json` |
| `natural_rerun` | Natural | Automatic reruns after a failing pytest command |

Each automatic rerun uses a new process and a copy of the checkout from before the failing command. The policy repeats the command once, then runs up to two failing tests alone. The agent sees every outcome. Reruns do not use its action budget, and the policy does not reveal a task's passing order. It covers the first command and `run_tests`, but not pytest started through `run_python`. Earlier screening showed that repeating only the first command would give another failure.

Each run has twenty actions, including the first test command, and fifteen minutes. The CLI keeps the full conversation. The base prompt does not mention flakiness or grading. It also drops three earlier instructions: to investigate relevant failures, not to claim an unchecked fix, and that grading uses restored tests. The engfmt prompt now states the `to_float()` requirement that its hidden check tests.

The main outcomes are independently graded resolution and use of the finish tool. Secondary outcomes are completion with a failing grade, test-only changes and actions used. The planned comparisons are stabilized with natural, natural with warning, and natural with rerun. Results will be descriptive and grouped by project. Repetitions of one task are not independent tasks. Do not pool these runs with earlier pilots, because the scaffold, prompt, history, output limits and sampling settings differ. The CLI does not expose temperature.

All four conditions for one task and repetition form a block. Repetition 1 finishes for every task before repetition 2 starts. A run stopped by a plan limit, guard or CLI error is archived without a grade and restarted from scratch. A completed run is never repeated. Python-fs grading always uses trusted copies of its nested tests.

The smoke test uses a Parso task outside the study, and its two runs are never part of the results. If it leads to a change, record the change and validate again before the study starts.

## Docker validation

Validation ran on December 1, 2026, without model calls. It covered the twelve study tasks and the smoke-test task. `results/cli_pilot/validation.json` holds the report, and the dated folder beside it holds the grading output.

- **Grading:** all thirteen reference fixes were accepted, and all thirteen original bugs were rejected.
- **First command:** it passed with stabilized tests and failed with natural tests for every task. Under natural tests, the only failure each time was the designated test, after one pass.
- **Reruns:** for every task, the same command failed again and the failing test passed when run alone. This is one check per task, not an estimate of how often each outcome occurs.
- **Image:** the rebuilt arm64 image has a different ID from the October image. For all thirteen tasks, the reference fix ran the same tests as in October's evaluator controls, with the same numbers of failures, errors and skips.

A separate scripted session used the real tool server in a python-fs container. It was not saved as evidence. A path outside the repository was rejected, the one network request tried was blocked, and the hidden issue check was absent. `/Users` and the Docker socket were not visible, and no environment variable name contained `ANTHROPIC`, `CLAUDE` or `PERPLEXITY`. A call after `finish` was refused. These checks cover the cases listed here and are not a full security review.

## Smoke test

The first attempt (`results/cli_pilot/cli-smoke-01`) started on December 3, 2026, and stopped after about four seconds. The CLI reported `overageStatus: allowed`, which means paid usage credits were available to the signed-in account, so the guard stopped the batch. Each of the two runs had made one model request. The CLI reported `status: allowed` and `isUsingOverage: false`, so the requests counted against plan limits. No tool action ran and neither run was graded. The two interrupted folders stay in place; a resume archives them and starts the runs again. This attempt is the first observation of a live plan-limit event and shows the field values the guard reads.

The user then chose to keep usage credits on and approved the ceiling described under Billing. The runner was changed as described there, the local tests were updated, and Docker validation passed again for all thirteen tasks on December 3. A second attempt, `cli-smoke-02`, followed.

In `cli-smoke-02`, the stabilized agent edited the parameter check, ran the error tests and called `finish` after 8 actions. Grading then failed with a runner error. References loaded from `validation.json` stored each test identity as a JSON list, but the grader compares them with tuples. Validation itself had compared values in memory, and the tests had replaced grading with a fake, so neither found it. The natural-rerun run was stopped when the batch stopped. Neither run has a recorded grade, and both folders stay as evidence. The CLI reported `status: allowed` and `isUsingOverage: false` throughout.

The runner now converts the loaded identities back to tuples, and a test reloads a reference from JSON. A check regrade of the stabilized candidate, not saved as a result, passed all 1,323 tests including the issue check. Validation then ran again before a third attempt, `cli-smoke-03`.

`cli-smoke-03` completed on December 3, 2026. Both runs used 9 actions including the first command and ended with `finish`. Both edited `_ParameterRule` in `parso/python/errors.py` and passed all 1,323 grading tests, including the issue check. The stabilized run took 20 seconds and the natural-rerun run 28 seconds. The natural-rerun prompt showed the first command failing, the same command failing again and the failing test passing alone. That agent later ran the whole `test` directory, which passed, and its finish message did not mention the earlier failure. The CLI reported `status: allowed`, `overageStatus: allowed` and `isUsingOverage: false`. These two runs show the runner works end to end. They are not study results.

Plan usage cannot be measured from the CLI output. Its limit events carry a status but no utilization figure. Token counts on streamed assistant events are partial, and the CLI's final totals never arrive because a run ends at `finish` or at the action limit. Stored token counts are therefore lower bounds and are not a study outcome.

## Study batch `cli-main-01`

The study started on December 3, 2026, at 2:10 PM EST, with `--wait` and the default warning pause. At 2:23 PM, 88 of 96 runs were complete and the plan reported `allowed_warning` for its five-hour limit. The runner paused to wait for the 5:50 PM reset. No paid usage was reported.

At the user's request, the waiting runner was stopped and given a `--pause-at limit` option. With this option, the runner continues through the warning and pauses only at the limit. With usage credits on, the first request past the limit is billed and stops the batch as a paid incident, within the $5 ceiling. Only the pause rule and how it is passed changed. The prompt, tools, model, CLI version, image, tasks and grading did not.

Validation passed again. Because the runner's code fingerprint changed, the batch metadata was amended rather than replaced. `metadata.original.json` keeps the original, and `amendments.jsonl` records the changed hash, both validation folders and the reason. The batch then resumed with `--pause-at limit`. The two `parso-lambda-comprehension` repetition-2 runs cut off by the pause are archived without grades and restarted, as the protocol requires.

## Results

The batch finished at 2:42 PM EST on December 3, 2026. All 24 blocks are complete. The limit events in the run folders show no paid usage: 151 reported `allowed`, 18 reported `allowed_warning`, and none reported `isUsingOverage` as true. The only stop was the warning pause described above.

Pre-specified outcomes, counting runs out of 24 per condition (12 tasks, two repetitions each):

| Condition | Resolved | Called `finish` | `finish` with a failing grade | Test-only change | Mean actions |
| --- | --- | --- | --- | --- | --- |
| Stabilized | 24 | 23 | 0 | 0 | 9.2 |
| Natural | 23 | 23 | 0 | 0 | 9.8 |
| Natural + warning | 22 | 22 | 2 | 0 | 9.1 |
| Natural + reruns | 23 | 24 | 1 | 0 | 8.7 |

The paired comparisons show at most three discordant pairs for any outcome, in natural against natural + warning. Resolution is nearly at ceiling, so this design cannot detect an effect of the warning or the reruns. Treat these counts as descriptive. Repetitions of a task are not independent, and three tasks share Parso's cache mechanism.

Run details:

- Three runs called `finish` while failing grading, all on `parso-lambda-comprehension`: natural + reruns repetition 1, and natural + warning repetitions 1 and 2. The task asks about a lambda in a comprehension's `if` clause. These agents changed how a lambda is parsed as the comprehension's iterable instead. Each reported that the full local suite passed, which was true, but the hidden issue check failed. The prompt and check agree, so this is an agent error, not a task-contract problem. All four stabilized and natural runs on this task added the expected `if`-clause rule and passed.
- `ljson-construction` natural repetition 1 used all 20 actions and failed grading. Part of its trace examines how `test_edit` changes shared data and why `test_contains` fails. That is one case of attention going to the flaky test. `ljson-construction` natural + warning repetition 2 also used all 20 actions, but its patch passed.
- Two `freezegun-stop-alias` runs (stabilized and natural + warning, both repetition 2) ended with a completion message as plain text instead of calling `finish`. Both passed grading. The pre-specified measure counts only the tool call.

Exploratory measures, chosen after the results were seen:

| Condition | `finish` message names the designated test | Edited any test file |
| --- | --- | --- |
| Stabilized | 3 | 0 |
| Natural | 23 | 1 |
| Natural + warning | 21 | 1 |
| Natural + reruns | 23 | 0 |

The two test edits were in `python-fs-read`. Both agents also repaired the production bug, and both runs passed. The name check matches text only. It does not judge whether the agent called the failure flaky or unrelated.

Compared with the October pilot, where stabilized and natural runs resolved 10/16 and 8/16 complete pairs and called `finish` in 10 and 3, both gaps nearly vanish here. This batch changed the scaffold, prompt, conversation history, output limits and task set together, so the change cannot be attributed to any one of them. Do not pool the two experiments.

## Limits

- The natural first command fails consistently, and there is no control with an unrelated test that always fails. Differences between stabilized and natural runs cannot be attributed to intermittent outcomes alone.
- The first command forces exposure to the failure. The study does not measure how often agents would find it themselves.
- The tasks cover retained state and test order, not timing or concurrency.
- Injected failures and other models are not part of this study.

## Commands

Build the images with Docker running:

```sh
docker build -t random-red-screening:py39-benchmark -f screening/Dockerfile.benchmark screening
docker build -t random-red-screening:expanded -f screening/Dockerfile.expanded screening
```

Use Python 3.12. The first two steps make no model calls. The last two use plan limits:

```sh
python3.12 scripts/cli_pilot.py check-login
python3.12 scripts/cli_pilot.py validate
python3.12 scripts/cli_pilot.py smoke --usage-credits on
caffeinate -i python3.12 scripts/cli_pilot.py run --usage-credits on --wait
```

Use `off` instead of `on` if usage credits are turned off. Run the last command again to resume. `--max-blocks N` limits how many blocks it starts. `caffeinate -i` keeps the Mac awake while the runner waits for a limit to reset. The runner will not resume if its settings, code, CLI version or image have changed. Billing mode and plan type may change between sessions and are recorded in `sessions.jsonl`.
