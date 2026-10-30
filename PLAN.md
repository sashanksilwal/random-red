# Midpoint and completion plan

Updated October 30, 2026. Status labels distinguish completed local work, planned experiments, and unverified candidates.

## Research question and scope

Study agents repairing a deterministic bug while encountering an independently established flaky test. Primary evidence should use natural failures. A separate pass-to-fail injection instrument measures sensitivity to controlled outcome noise. Do not substitute “repair the flaky test” for the bug task without explicitly changing the research question.

## Proposal feedback and response

The instructor asked for details of FlakiMe's injection, justification of its quality and representativeness, reconsideration of SWE-bench Verified in light of leakage, and use of existing benchmarks with known flaky tests.

| Concern | Concrete response | Evidence/status |
| --- | --- | --- |
| What does FlakiMe inject? | Explain the JUnit runner example's exception after a passing execution and distinguish the Python adaptation. | Verified against the original paper; report Section 2.1. |
| Is injection representative? | Treat independent outcome noise as a limited instrument. Compare actual natural traces, conditional patterns, order effects, exposure, and behavior before generalizing. | Protocol designed; validation not run. |
| Why SWE-bench Verified? | Remove it as the primary sampling frame; explain the primary-source audit and its nonrandom audited subset. | Report Section 1. |
| Why not known flaky tests? | Audit pinned IDoFT Python metadata; screen naturally flaky tests and independent bug tasks. Consider ReproFlake if an executable cohort cannot be built. | Audit complete; local natural reproduction pending. |

Primary references: [FlakiMe](https://arxiv.org/abs/1912.03197), [OpenAI audit](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/), [IDoFT](https://github.com/TestingResearchIllinois/idoft), [FlaPy](https://arxiv.org/abs/2305.04793), [ReproFlake](https://arxiv.org/abs/2605.21677).

## Completed here

- Moved the two supplied PDFs and the earlier proposal folder into the project.
- Recovered the earlier ACM LaTeX source; preserved it without overwriting it.
- Downloaded and pinned the IDoFT Python CSV and its documentation with SHA-256 provenance.
- Audited 1,618 rows and generated a deterministic twelve-project screening queue.
- Implemented explicit, selected-test pass-to-fail noise with persistent seeded event logging.
- Verified the prototype with 14 local integration checks.
- Completed the revised midpoint report, expected findings, threats, and remaining-work plan; compiled and visually reviewed its four ACM-format pages.

There were no prior team implementation results supplied. No agent resolution figures are available. The Docker daemon was unavailable; a containerized experiment has not been run.

## Execution gates

1. **November 1: midpoint delivery.** Build and visually inspect the PDF; check sources, authors, requirements, and the eight-page limit. Team members review the report and agree on responsibilities. Course submission remains a human action unless separately requested.
2. **November 2–8: establish feasibility.** Screen the twelve candidates. Pin environments and revisions. Reproduce pass and fail on unchanged code, including complete test orders. Pair a separate deterministic issue with hidden regression checks and an independent stabilization patch. Test reference/stabilization patch combinations. Aim for six tasks across three repositories; record every exclusion and failure. If too few qualify, explicitly narrow the study.
3. **November 9–15: implement the experiment pipeline.** Build isolated checkouts, protected evaluator/state, command mediation, trace capture, and bounded reruns. Fix a model version, prompt, scaffold, and budget after a cost pilot. Pilot budgets: 40 tool calls and 20 minutes, not yet frozen. Do not start paid experiments without an agreed model and spending scope.
4. **November 16–29: collect main evidence.** Six tasks × four natural conditions × three trajectories = 72. Run natural conditions first. Then three synthetic probabilities × six tasks × three repetitions = 54 more, reusing the 18 clean trajectories. Main total: 126. Extend only if screening and cost allow.
5. **November 30–December 6: analyze.** Grade trusted tests with injection disabled. Estimate paired resolution differences with task-level uncertainty. Double-label a trace sample and report agreement. Inspect false success claims and test edits in context.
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

RQ1 measures independently test-validated resolution and cost. RQ2 uses `docs/codebook.md`. RQ3 compares warnings and a maximum of three additional full-command reruns while showing all outcomes. Use task-level resampling for repeated trajectories, disclose the small sample, and separate infrastructure failures. Natural and synthetic arms remain separately reported. Do not infer semantic correctness solely from passing tests or infer real-world prevalence from this screened sample.
