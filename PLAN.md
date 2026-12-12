# Midpoint and completion plan

The November 25 warning study is reported separately from the December CLI mitigation experiment. All 90 runs passed independent grading. Eleven of 30 warned runs changed test files, compared with zero of 30 unwarned natural runs. See [protocol, incidents and results](docs/main_study.md). Verify offline with `.venv/bin/python scripts/summarize_main_study.py main-01`.

Updated October 30, 2026. Status labels distinguish completed local work, planned experiments, and unverified candidates.

## Research question and scope

Study agents repairing a deterministic bug while encountering an independently established flaky test. Primary evidence should use natural failures. A separate pass-to-fail injection instrument measures sensitivity to controlled outcome noise. Do not substitute “repair the flaky test” for the bug task without explicitly changing the research question.

## Proposal feedback and response

The instructor asked for details of FlakiMe's injection, justification of its quality and representativeness, reconsideration of SWE-bench Verified in light of leakage, and use of existing benchmarks with known flaky tests.

| Concern | Concrete response | Evidence/status |
| --- | --- | --- |
| What does FlakiMe inject? | Explain the JUnit runner example's exception after a passing execution and distinguish the Python adaptation. | Verified against the original paper; report Section 2.1. |
| Is injection representative? | Treat independent outcome noise as a limited instrument. Compare actual natural traces, conditional patterns, order effects, exposure, and behavior before generalizing. | Real NIO sequences reproduced; comparisons of agent behavior under natural and injected feedback remain planned. |
| Why SWE-bench Verified? | Remove it as the primary sampling frame; explain the primary-source audit and its nonrandom audited subset. | Report Section 1. |
| Why not known flaky tests? | Audit pinned IDoFT Python metadata; screen naturally flaky tests and independent bug tasks. Consider ReproFlake if an executable cohort cannot be built. | Four recorded failures reproduced; six historical pairings validated across three repositories. |

Primary references: [FlakiMe](https://arxiv.org/abs/1912.03197), [OpenAI audit](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/), [IDoFT](https://github.com/TestingResearchIllinois/idoft), [FlaPy](https://arxiv.org/abs/2305.04793), [ReproFlake](https://arxiv.org/abs/2605.21677).

## Completed here

- Moved the two supplied PDFs and the earlier proposal folder into the project.
- Recovered the earlier ACM LaTeX source; preserved it without overwriting it.
- Downloaded and pinned the IDoFT Python CSV and its documentation with SHA-256 provenance.
- Audited 1,618 rows and generated a deterministic twelve-project screening queue.
- Implemented explicit, selected-test pass-to-fail noise with persistent seeded event logging.
- Verified the prototype with 14 local integration checks.
- Completed the revised midpoint report, expected findings, threats, and remaining-work plan. The current ACM report includes the new screening results and uses the original proposal's plain language.
- Enabled the installed container runtime and built a digest-pinned Python 3.9 screening image.
- Reproduced the four documented NIO failures for 30 trials each and checked their stabilization patches.
- Validated six historical bug/flake pairings across three repositories with 30 trials in each of four patch combinations. The selected evidence contains 1,680 targeted pytest subprocesses.
- Ran broader suites, retained the initial ljson failures, strengthened its data isolation without changing assertions, and reran the affected checks. Final broader reference-fixed suites pass.
- Added full output, hash verification, a screening ledger, and evidence-validation checks. See `docs/screening.md` and `results/cohort_screening.json`.
- Installed the requested Humanizer skill, preserved a pinned team copy and license, and added a project paper-writing skill to keep future revisions in the proposal's voice.

There were no prior team implementation results supplied. Two local-model engineering trajectories are retained, along with a separate paid pilot. These small pilots do not establish model robustness; see `docs/local_pilot.md` and `docs/perplexity_pilot.md`. Two tasks per project share a flaky mechanism. We also completed ordinary test-order checks in Observed and both historical ljson task revisions, with 30 trials per order and variant. These add inter-test order coverage without increasing the six-bug task count. See `results/test_order_screening.json` and the paper's measured figure.

## Execution gates

1. **November 1: midpoint delivery.** Build and visually inspect the PDF; check sources, authors, requirements, and the eight-page limit. Team members review the report and agree on responsibilities. Course submission remains a human action unless separately requested.
2. **November 2–8: integrate the validated cohort and expand coverage.** Six historical pairings have passed local feasibility checks. Turn these into evaluator-isolated agent tasks, remove reference patches and evaluator checks from agent-visible material, and freeze commands and state lifetime. Continue screening the remaining candidates and seek order-dependent, timing, and concurrency cases. Do not count unexecuted candidates as evidence.
3. **November 9–15: implement the experiment pipeline.** Build isolated checkouts, protected evaluator/state, command mediation, trace capture, and bounded reruns. Fix a model version, prompt, scaffold, and budget after a cost pilot. Pilot budgets: 40 tool calls and 20 minutes, not yet frozen. Do not start paid experiments without an agreed model and spending scope.
4. **November 16–29: collect main evidence.** Six tasks × four natural conditions × three trajectories = 72. Run natural conditions first. Then three synthetic probabilities × six tasks × three repetitions = 54 more, reusing the 18 clean trajectories. Main total: 126. Extend only if screening and cost allow.
5. **November 30–December 6: analyze.** Grade trusted tests with injection disabled. Report paired task outcomes grouped by project; retain shared mechanisms and repeated trajectories together in any exploratory resampling. Double-label a trace sample and report agreement. Inspect false success claims and test edits in context.
6. **Remaining project period:** finish report, presentation, reproduction instructions, and evidence review. Additional model families and twelve-task expansion are optional extensions.

## Cohort admission checklist

- Identifiable repository revision, interpreter, dependencies, and test commands.
- Actual pass and fail logs on unchanged code; 30 initial trials, up to 100 for screening.
- For order dependence: passing order and failing predecessor/victim order, with isolation behavior recorded.
- A separate deterministic bug and a reference patch that satisfies issue-specific checks.
- Stabilization leaves the bug unresolved; reference bug fix works in both environments.
- Minimal stabilization does not change the bug's intended functionality or evaluator semantics.
- Fixed tests and hidden checks remain outside the agent's authority to redefine success.
- No eligible status based solely on a metadata label or a passing rerun budget.

## Outcome and interpretation rules

RQ1 measures independently test-validated resolution and cost. RQ2 uses `docs/codebook.md`. RQ3 compares warnings and a maximum of three additional full-command reruns while showing all outcomes. Use project-level grouping for tasks that share mechanisms, disclose the three-project sample, and separate infrastructure failures. Natural and synthetic arms remain separately reported. Do not infer semantic correctness solely from passing tests or infer real-world prevalence from this screened sample.


## October 30 expansion

The twenty-task cohort is now validated across seven repositories, including the original six tasks once. All four patch combinations passed thirty-trial separation checks, using 5,280 pytest commands. An evaluator-isolated runner supports the cohort and passed twenty buggy/twenty fixed controls before inference. The new pilot uses one trajectory per condition under a separately authorized $7 budget and $6.50 operational ceiling. Its complete pairs and budget censoring must remain separate from the original pilots. See `docs/expanded_pilot.md` and the expanded verifiers.

The earlier six-task, 126-run main-study arithmetic above is superseded as a scope estimate: twenty tasks × four natural conditions × three runs would require 240 trajectories, plus 180 for three injection rates (420 total). This is an unfunded planning scenario; no additional paid study is authorized. Review the engfmt prompt/hidden-check mismatch, protocol failures, project clustering, and actual pilot costs before fixing the main study's scope. Warning, rerun, injection, and independent double-labeling remain planned.

## November 25 final-report status

Execution gates 2 through 5 above were not run: there is no main study, and no agent ran with a warning, a rerun policy, or injected failures. The final report presents the October 30 evidence as a feasibility study. Two offline analyses were added from retained records: a rule-based behavior audit of the expanded-pilot traces and a replay of the rerun policy against screening trials (`docs/trace_behavior.md`). Independent double-labeling remains a human step; the sheet and agreement script are ready. No additional paid inference is authorized.

## December 3 mitigation study

The warning and rerun comparison ran through the Claude Code CLI on a plan login, with no per-token spending. Twelve tasks (all nine non-Parso tasks and three seeded Parso tasks) ran under stabilized, natural, natural + warning, and natural + rerun conditions, two runs each: 96 runs, all complete. The rerun condition repeats a failing command once and runs up to two failing tests alone, because screening showed that repeating the command alone never passes. Agents resolved 22 to 24 of 24 runs in every condition, so the experiment cannot show whether mitigations help. See `docs/cli_pilot.md`. The user approved up to $5 of usage-credit charges as a ceiling for this study; none was reported. Injection runs, a model-family comparison, harder tasks, an always-failing control, and independent double-labeling remain future work.
