# Claim-to-evidence map

This map separates completed midpoint evidence from questions that still need agent runs.

| Claim | Evidence | What it establishes |
| --- | --- | --- |
| The pinned Python snapshot contains 1,618 rows from 342 projects | `data/idoft/provenance.json`, `results/idoft_audit.json`, `scripts/audit_idoft.py` | Metadata counts, not executable benchmark size or population prevalence |
| Four recorded failures reproduce after repeated execution | `results/screening/characterization30/`, selected by `results/cohort_screening.json` | Thirty fresh-copy trials per natural/stabilized variant; pass/fail versus pass/pass within one pytest process |
| Six historical bugs coexist with separately fixable flakiness | `screening/cases.json`, reference/stabilization patches, `results/cohort_screening.json` | All four patch combinations satisfy targeted checks over thirty trials; six bug tasks across three projects |
| Broader reference-fixed suites pass | Final broader evidence selected in `screening/evidence_selection.json` | Single broader runs: Parso 1,321 per task; ljson 32/34; python-fs 31/33. Earlier failures are retained |
| Ordinary test order changes the outcome | `screening/order_cases.json`, `results/test_order_screening.json`, `results/screening/test-order30/` | Two distinct upstream tests, no repeat plugin or injected failure; thirty trials per order and variant |
| Both historical ljson bugs remain separate from the order failure | Natural/stabilized and buggy/fixed variants in `test-order30` | Alternate execution protocols for two existing tasks; not two additional independent bug tasks |
| The order table uses observed counts | `scripts/plot_order_results.py`, `results/test_order_screening.json`, `midpoint/random_red_midpoint.tex` (current table); `midpoint/figures/test_order.pdf` (retained figure) | Observed and both historical ljson revisions, before the production repair; no synthetic measurements or confidence claims |
| The injection plugin preserves declared outcomes | `results/prototype_tests.xml`, `tests/test_plugin.py` | Fourteen integration checks, not natural-mechanism realism |
| Evidence verification rejects common invalid records | `tests/test_screening_evidence.py`, `results/local_tests.xml` | Four evidence checks; the complete suite also includes four spending-boundary checks, two expanded-budget checks, and eight trace-audit checks, for thirty-two checks total |
| Local inference, tools, and independent grading execute | `results/local_pilot/local-smoke-01/`, `scripts/summarize_local_pilot.py` | Two budget-limited runs; neither solves the issue; evaluator controls distinguish buggy and fixed code |
| A paid model can use the controlled ljson task pipeline | `results/perplexity_pilot/`, `results/perplexity_pilot_summary.json`, cost ledger | Small pilot across two bugs sharing one project/mechanism; descriptive paired outcomes only |
| Flaky feedback changes coding-agent resolution or behavior in general | Main comparison incomplete | The pilots cannot estimate a general causal effect |
| Warnings or reruns improve coding-agent performance | No completed evidence yet | Planned comparison; a passing rerun alone is not proof of a correct patch |

Run `python3 scripts/summarize_screening.py` and `python3 scripts/summarize_orders.py` to verify the retained evidence. All repeated trials use controlled history or order; do not reinterpret the pass/fail counts as independent draws at a natural failure probability.

## Expanded cohort

| Claim | Evidence | What it establishes |
| --- | --- | --- |
| Twenty historical bugs in seven repositories pass patch-separation checks | `results/expanded_screening_summary.json`, `screening/expanded_evidence_selection.json`, `scripts/summarize_expanded_screening.py` | Thirty trials per production/test patch combination; 5,280 pytest commands; includes the earlier six tasks once |
| The expanded grader collects issue checks explicitly | `results/expanded_pilot/expanded-paid-02/evaluator_controls.json`, separate `issue.xml` and `tests.xml` | Twenty positive and twenty negative controls before inference; repository configuration cannot silently omit issue checks |
| Broader expanded profiles have no unexpected reference failures | Selected `expanded-broad-v1/v2/v3` evidence | One broader profile per task; known skips/xfails retained; yamicache's 10,000-thread stress file explicitly excluded |

Expanded tasks are clustered: eleven Parso tasks share the cache mechanism. Four OD tasks use two distinct tests; sixteen NIO tasks repeat one test within a process. These are retained-state mechanisms, not timing/concurrency coverage. The new paid ledger is separate from the earlier eight-run pilot.

| Expanded paid outcomes | `results/expanded_pilot_summary.json`, `scripts/summarize_expanded_pilot.py` | Sixteen completed task pairs in six repositories: 10/16 stabilized versus 8/16 natural; eight other scheduled runs are budget censored |
| Costs and coverage | `results/expanded_budget.json`, frozen metadata and all forty scheduled records | 474 requests, $6.23181; 32 terminal protocol runs, four interrupted model-started runs, four with no model calls |
| Task-contract review | `results/expanded_task_contract_review.json` | engfmt candidates satisfy the stated conversion but fail an additional getter assertion; exclusion sensitivity is 10/15 versus 8/15 |
| Nested-test grading correction | `results/expanded_grading_audit/summary.json`, `scripts/audit_expanded_grading.py` | Four python-fs candidates regraded with trusted nested tests and separate positive/negative controls; no resolution outcome changes |

| Worked expanded ljson comparison | `results/expanded_trace_example.json`, `scripts/summarize_trace_example.py` and hashed source paths | Identical final production patch, C finishes at action 12, N runs a successful direct check at 16 then reads/searches through 20; both final grades pass 32 checks; no causal or independent-annotation claim |

## Final report additions

| Claim | Evidence | What it establishes |
| --- | --- | --- |
| Agents declared completion in ten stabilized and three natural runs; nine natural runs ran the designated test again, three reproducing its failure | `results/trace_behavior.json`, `scripts/analyze_trace_behavior.py`, `docs/trace_behavior.md` | Rule-based counts over recorded actions in the sixteen complete pairs; not human labels and not a causal estimate |
| Two natural runs changed only test code and left the bug unfixed | Same audit; `candidate.diff` for Parso line-endings and python-fs read | Final changed files are test paths only; both fail independent grading. Reading of the diffs is a single inspection |
| Repeating the first command never passed in screening | `rerun_replay` in `results/trace_behavior.json`, from `results/screening/expanded-characterization30/` | Thirty fresh trials for each of twenty tasks; a replay of retained trials, not an agent run under a rerun policy |
| Independent double-labeling and agreement | `results/trace_labeling_sheet.csv`, `scripts/label_agreement.py` | Tooling only; no filled sheets and no agreement figure exist |

## Main mitigation analysis

| Claim | Evidence | What it establishes |
| --- | --- | --- |
| Devstral resolved 3, 4, 8, and 4 of 24 runs under C, N, W, and R | `results/qwen_study/devstral-porsche-01/summary.json` and per-run grades | 24 complete matched blocks over twelve historical tasks |
| Six matched repairs passed only under W and two passed only under N | `comparisons` in the Devstral summary | Exploratory warning comparison. The report focus was selected after results were observed, and repetitions share tasks |
| Qwen 7B resolved none of 96 runs and successfully edited tests in 2 C, 14 N, 16 W, and 15 R runs | `results/qwen_study/qwen-porsche-01/summary.json` and retained action logs | Supplementary behavioral counts from successful edit actions |

## Supplementary Sonnet mitigation experiment (December 3, 2026)

| Claim | Evidence | What it establishes |
| --- | --- | --- |
| Every condition's first feedback and grader behaved as designed before any agent run | `results/cli_pilot/validation.json` and its dated folders, `scripts/cli_pilot.py validate` | Thirteen tasks: reference fixes accepted, bugs rejected, first command passes under stabilized tests and fails under natural tests, and under reruns the repeated command fails while the test alone passes. One check per task, not a rate |
| Agents resolved 24, 23, 22, and 23 of 24 runs under C, N, W, and R | `results/cli_pilot/cli-main-01-summary.json`, `scripts/summarize_cli_pilot.py` | Descriptive counts over 24 complete blocks; at most three discordant pairs in any comparison; near ceiling, so no mitigation effect can be estimated |
| Three completion statements came with failing grades, all on the Parso lambda task | Same summary; `runs/parso-lambda-comprehension-*/grading/issue.xml` and `candidate.diff` | The agents changed the comprehension iterable instead of the `if` clause; the C and N runs on that task added the expected rule. Single inspection |
| Natural-test finish messages usually name the designated test | `exploratory_after_results` in the same summary | Name matching only, chosen after the results; not a judgment of recognition |
| No paid usage was reported | Limit events in `results/cli_pilot/cli-main-01/runs/*/events.jsonl`; `stops.jsonl`, `sessions.jsonl`, `amendments.jsonl` | 169 limit events, none with `isUsingOverage`; one warning pause; the runner's pause rule was amended and recorded |
| The October stopping gap did not reappear | Compare `results/trace_behavior.json` with the CLI summary | The setups differ in scaffold, prompt, history, output limit, and task set; no single cause is identified and the experiments are not pooled |

| All 90 main-study runs pass independent grading and end with a final message | `results/main_study_summary.json`, `results/main_study/main-01/`, `scripts/summarize_main_study.py` | Claude Code 2.1.318 with Sonnet 5.5; ten tasks, three conditions, three repetitions. A ceiling result: it cannot show a resolution effect in either direction |
| Eleven warned runs changed test files; no unwarned run did | Same summary; each run's `candidate.diff` | Rule-based check of final diffs. No changed test line removes an assertion or adds a skip, sleep or retry |
| Main-study runs were isolated | Each run's `stream.jsonl` and `hook.jsonl`; isolation recomputed by the verifier | Every executed tool call has a hook record; shell commands ran in a network-less container; no extra tools, MCP servers, skills or non-built-in plugins |
| Three main-study grades were rebuilt offline | `grading_recovered/` and `recovered` fields in three run summaries; `docs/main_study.md` | Harness error after the agents finished; candidate files were already saved; no agent run was repeated |
