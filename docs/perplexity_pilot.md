# Paid pilot through Perplexity

The user authorized at most **$5 total** for experiments and selected Perplexity. The runner uses a $4.50 operational ceiling to leave headroom. This is a one-time pilot authorization; it does not authorize later paid runs or purchases. Costs reported below cover this runner's requests, not unrelated account activity.

## Fixed protocol

`configs/perplexity_pilot.json` was saved before the first paid request. The planned schedule has eight trajectories: two historical ljson bugs, natural and stabilized tests, and two repetitions. Condition order is seeded before execution. Each run has 20 actions including a compulsory initial polluter-then-victim test, a ten-minute limit, and at most 1,024 output tokens per request. The system prompt, issue, and last four action/result exchanges stay in context. There is no provider decoding seed; the ordering seed does not make inference deterministic.

The model is `anthropic/claude-sonnet-5-5` via Perplexity's Agent API. The live model-list endpoint and [official rate card](https://docs.perplexity.ai/docs/agent-api/models) both reported $2 per million input tokens, $10 per million output tokens, and $2.50 per million cache-write tokens on October 30, 2026. An explicit model is used with no fallback, search, or provider-side tools. The [Agent API](https://docs.perplexity.ai/docs/agent-api/quickstart) supports this model-only configuration. Local task tools run inside the same isolated Docker setup as the local-model pilot.

The paid and local pilots have different models and budgets. They are not pooled into one model-performance comparison. Both retain failures rather than running until a preferred outcome appears.

## Retained results

All eight planned trajectories finished. Across 131 model requests, the provider reported **$1.40085** total. The empty-table task resolved in 2/2 stabilized and 2/2 natural runs; construction resolved in 0/2 runs in each condition. Stabilized empty-table runs finished after 10 and 9 actions. Both natural empty-table runs applied the same production repair, encountered the remaining order failure, and continued to the 20-action limit. The four construction runs also reached that limit without production edits. No run has a completion claim contradicted by its independent grade; six runs have no completion statement.

These are descriptive observations under this scaffold, not an estimate of a general flakiness effect. No paid reruns were selected or discarded.

## Cost accounting

Before each HTTP request, the runner reserves a conservative amount using twice the full UTF-8 request size plus 4,096 overhead tokens at the largest applicable input/cache-write rate, plus the entire allowed output. It writes this reservation atomically to `results/perplexity_budget.json` before transmission. A process lock prevents concurrent pilot runners from spending against stale totals.

A response replaces the reservation with the provider's USD `usage.cost.total_cost` only when it is nonnegative and no larger than the reservation. Missing/implausible costs stop the study. A failed or timed-out request keeps the full reservation and is not automatically retried. The next request is refused if its reservation would exceed $4.50. The run uses no billed search or sandbox tools. No API keys are written to evidence, prompts, terminal output, or Git; `.env.local` is ignored.

## Grading and interpretation

Before inference, fresh trusted grading rejects the unmodified buggy production code and accepts the reference-fixed code for both tasks. Final grading copies only candidate production files into a fresh stabilized checkout, with the original suite and hidden issue check restored. Agent-edited tests cannot redefine these checks. The grader is not returned to the agent during the trajectory.

The compact derived results are in `results/perplexity_pilot_summary.json`. Full per-step requests, responses, actions, test output, candidates, and independent JUnit grades are in `results/perplexity_pilot/paid-pilot-01/`. Verify them and recompute the summary with:

```sh
.venv/bin/python scripts/summarize_perplexity_pilot.py
```

There are two bugs but only one project and one shared order-dependent mechanism. Two runs per condition cannot support a reliable effect estimate. Compulsory exposure differs from agents choosing their own first test command. A short rolling context may also prevent the model from retaining useful file inspection. Test-validated resolution is not proof of full semantic correctness. Warning, rerun, synthetic-noise, additional-project and timing/concurrency comparisons remain unfinished.

## Reproduction

The model is a provider alias, not immutable weights. Preserve the response model IDs and execution date when interpreting reruns. Prepare Docker and source repositories as described in `docs/screening.md`, save a funded `PERPLEXITY_API_KEY` in the ignored `.env.local`, and obtain explicit authorization for any additional spend. Never reset or remove the shared budget ledger to bypass the existing cap.
