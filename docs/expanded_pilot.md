# Expanded $7 experiment

The user selected a new $7 experiment targeting twenty distinct production bugs, two conditions (natural and stabilized tests), and one trajectory per task/condition. This is a separate authorization from the earlier eight-run $1.40085 pilot. The new operational ceiling is $6.50 with $0.50 headroom. Its ledger is `results/expanded_budget.json`; the original `results/perplexity_budget.json` is preserved.

## Admission and cohort

`screening/expanded_candidates.json` defines the twenty frozen candidate records across Parso, ljson, python-fs, mdutils, yamicache, engfmt and Freezegun. Six overlap the earlier validated cohort. A candidate count is not a completed benchmark or a model result. `scripts/summarize_expanded_screening.py` admits the cohort only after all thirty-trial patch-separation checks and the declared broader profiles pass. `screening/expanded_evidence_selection.json` identifies retained and superseded attempts.

The two patches have separate roles: the production reference fixes a historical issue; the test-state cleanup removes the naturally reproduced failure. Tests retain their assertions. Known adaptations:

- mdutils TOC: both conditions use the upstream corrected anchor expectations, because the old test expected the erroneous punctuation. This common test patch is recorded separately from state cleanup and production repair.
- mdutils state: a test-only fixture restores the working directory after each test. The upstream proposed production path/API changes are not used for stabilization.
- Freezegun: at this older revision, cleanup must remove both `sys.modules['tests.another_module']` and the package's `another_module` attribute. The first incomplete cleanup and its failed repeated trial are retained.
- yamicache: the declared broader profile excludes `tests/test_threading.py`, whose stress test starts 10,000 threads and exceeds the fixed container process budget. Included tests and assertions are unchanged. This is a scoped regression suite, not a claim that the complete upstream suite passes.
- The initial mdutils long-link regression had no spaces and did not expose the wrapping defect. It was replaced before paid runs with a long, spaced link label that distinguishes the historical bug and fix. Both versions remain in the artifact.
- A Parso async-comprehension candidate with Python 3.9 diagnostic-wording mismatches is excluded; it is not counted among the final twenty.

Pinned project revisions, reference commits, cleanup sources, patch hashes, source archive hashes, exact commands and compressed full output are retained. The expanded image inherits the existing Python 3.9/pytest benchmark profile and adds only pinned six and python-dateutil dependencies. Target execution has no network access.

## Agent protocol

The model is the explicit Perplexity alias `anthropic/claude-sonnet-5-5`, with live rates checked before inference and no model fallback or web search. Temperature 0.2; no decoding seed. Each trajectory has twenty actions including the mandatory initial failure-exposing command, at most 1,024 output tokens per request and a ten-minute cutoff checked before each model step. The prompt retains the issue/initial feedback and the last four action/result exchanges. The expanded prompt states the action budget explicitly. Dispatch order is randomized with seed 41; at most four trajectories execute concurrently. This is not a controlled comparison with the earlier, differently configured pilots.

Natural inter-test order cases run two distinct tests. NIO cases execute the selected test twice in one pytest process using pytest-repeat. The same command runs in either condition. Later commands remain the agent's choice. Case-specific broader-suite exclusions apply in either condition.

Agent tools expose only the task container. Reference patches, evaluator files, API keys and host tools remain outside it. The evaluator copies only declared production paths into a fresh stabilized checkout with trusted tests and the issue regression restored. Candidate test edits cannot change the grading suite. Before inference, the evaluator must reject every unmodified bug and accept every reference repair. Final candidate grading must preserve the reference control's collected test identities and declared skip count, as well as pass the issue checks.

All new requests reserve worst-case cost before transmission under a shared process/thread lock. Actual finite USD costs reconcile reservations; uncertain charges retain them. The batch stops if the next reservation cannot fit. No automatic paid retry or successful-run selection is allowed. The spending cap takes precedence over completing all forty scheduled trajectories.

## Interpretation

Twenty bug tasks remain clustered by project and mechanism, with Parso contributing eleven. One trajectory per condition gives no within-task estimate of model variability. Report paired outcomes and project coverage, without treating all trials, tasks or commands as independent population samples. The natural failures still concern retained state and order; timing and concurrency coverage remains unestablished. Expected failures and platform skips in upstream suites must be reported separately from passing checks.

## Collection and contract review

All twenty tasks passed the thirty-trial separation checks, totaling 5,280 pytest commands across seven repositories. `results/expanded_collection_review.json` records actual broad-suite issue collection. The frozen summary's default scope string describes intended inclusion, but twelve repository profiles omit the root-level issue file under project collection settings. Separate targeted regression commands always run it explicitly. The final paid grader likewise runs `issue.xml` and the trusted repository `tests.xml` separately.

The first expanded attempt (`expanded-paid-01`) stopped during no-cost evaluator controls because those settings omitted the issue file. Its driver snapshot and results are retained. The corrected frozen attempt (`expanded-paid-02`) passed twenty positive and twenty negative controls before inference. Its metadata records the driver hash; auxiliary dependency hashes were captured during inference and are labeled accordingly.

An artifact review found that engfmt's hidden test additionally checks `Quantity.to_float()`'s return type, while the issue prompt requests only `float(Quantity(integer))`. Both candidate patches satisfy the stated conversion but fail the extra assertion. `results/expanded_task_contract_review.json` preserves this finding and candidate hashes. The frozen primary grades remain unchanged; a separate sensitivity analysis excludes the pair. No claim of independent human annotation is made.

## Verified outcome

The run made 474 requests for $6.23181. Sixteen pairs (32 trajectories) completed under the protocol across six repositories. Four additional trajectories started but were interrupted by the shared reservation cap; four received no model calls. All forty scheduled records remain. At-stop test results in incomplete runs are not completed-pair outcomes. The four censored tasks are Freezegun stopped-alias and Parso debug-conversion, encoding-cookie and Unicode f-string.

For the sixteen complete pairs, stabilized tests resolve 10/16 and natural tests 8/16. Six pass both, four stabilized only, two natural only and four neither. Excluding the engfmt contract mismatch gives 10/15 versus 8/15. Four output-limit protocol failures (three natural, one stabilized) remain in primary counts; excluding their task pairs gives 8/12 versus 7/12. These are descriptive sensitivities, not general effect estimates.

The final verifier also found nested tests under the declared `fs` production path. The frozen grader copied those candidate tests. `scripts/audit_expanded_grading.py` regraded all four python-fs candidates using individual non-test source paths, preserving fresh stabilized `fs/tests`, and checked positive/negative controls. No outcome changed. Original grades remain untouched in the paid run; corrected grades, test baseline hashes and the audit source hash are in `results/expanded_grading_audit/`. This audit incurred no model charges. The offline expanded verifier checks both grades and uses the corrected results in analysis.

Of the six pairs that pass both conditions, four natural runs reach the action limit while their stabilized partners finish earlier. Full trace annotation and inter-rater agreement remain pending. Earlier pilots use different budgets or prompts and are reported separately.


## Worked trajectory comparison

The October 31 report revision inspects the expanded ljson empty-table pair because both runs have the same final production-file changes and pass all 32 final independent checks. `scripts/summarize_trace_example.py` extracts the action sequence into `results/expanded_trace_example.json` and records hashes of the underlying logs, initial feedback, candidate files and grading XML. It makes no model requests.

Actions are numbered from one, including the compulsory initial two-test command. Stabilized feedback passes; natural feedback fails. C makes the two production edits at actions 7–8, runs a successful direct check at 10 and six passing module tests at 11, and finishes at 12. N makes the same edits at 11–12, runs a successful direct check at 16, then searches/reads at 17–20 without another edit, test command or completion statement. The independent grader runs only at the end; no intermediate hidden-test grade is claimed. This example describes observable actions, not the agent's internal motivation or a causal estimate. It is not independent team annotation.

The report's expanded table groups cases by project and marks four output-limit terminations with a dagger and both engfmt contract-mismatch grades with a double dagger. Markers preserve the original zeros and denominators. Budget-interrupted or unstarted runs remain B. Billing reservations and detailed stopping mechanics stay documented here and in the frozen driver rather than dominating the paper's results discussion.
