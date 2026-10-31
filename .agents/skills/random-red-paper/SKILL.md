---
name: random-red-paper
description: Draft or revise the Random Red paper in the original proposal's plain style, using Humanizer while preserving scientific claims, evidence, citations, and ACM formatting.
---

# Random Red paper writing

Use this skill when writing or revising this project's proposal, midpoint report, or final paper. Resolve project paths from the repository root. For general editing patterns, read the pinned [Humanizer skill](../humanizer/SKILL.md). Keep the upstream package unchanged.

## Match the proposal

Read `propoal/outputs/main.tex` as the writing sample. It uses direct statements such as “Agents use test output to choose their next step” and explains what an agent can do with concrete verbs. Match that voice:

- Prefer familiar words and short sentences. Vary sentence length when a longer sentence makes a connection clearer.
- Explain a mechanism before naming it. For example, say that one test leaves data used by the next before introducing state pollution.
- Use “we” for study choices and completed work. Keep technical descriptions neutral; do not invent opinions or personal anecdotes.
- Use the proposal's academic tone and section conventions. Avoid sales language, dramatic closers, repeated disclaimers, and process narration that does not help the reader understand the study.
- Keep necessary scope statements. Rewriting cannot turn a hypothesis into a finding or a local check into an agent experiment.

## Check claims before polishing

Read `results/cohort_screening.json`, `results/test_order_screening.json`, `screening/evidence_selection.json`, and `docs/screening.md` when discussing progress. Use `PLAN.md` and `configs/study.json` for planned experiments. For expanded-cohort claims, also read `results/expanded_screening_summary.json`, `results/expanded_pilot_summary.json`, and `docs/expanded_pilot.md`. Check collection review, engfmt contract review, and the corrected nested-test grading before interpreting results. Resolve inconsistencies before rewriting. A repository count, test count, run count, and number of independent failure mechanisms are different quantities. Keep the twenty validated tasks separate from sixteen complete paid task pairs; budget-interrupted and unstarted runs do not enter the completed-pair comparison. The order protocols do not increase the number of distinct bug tasks.

Natural NIO sequences depend on earlier execution state. Do not describe their observed pass/fail pairs as independent random failures with a 50% rate. Two tasks from one project may share the same flaky mechanism. Passing reference checks is incomplete evidence of semantic correctness.

## Revise and verify

Edit `midpoint/random_red_midpoint.tex` in place. Preserve author details, citation keys and targets, numbers, table data, code identifiers, commands, and paths unless a separate factual correction is supported. Cut repeated prose, split dense sentences, and read the result against the proposal sample. Apply Humanizer to the whole passage instead of replacing a few words mechanically.

Build with `python3 scripts/build_report.py`. Keep the actual ACM `acmart`/`sigconf` format and the eight-page limit. Render and inspect every page after revisions. Check for overflow, broken references, unreadable tables, and lost claims. Long inline code can cross a column boundary; rewrite it or use breakable code markup and inspect the result. The user wants the first workflow figure retained and the second visual represented as a native ACM table. Preserve the remaining figure assets for later. Save only the final prose in the paper; keep drafting commentary out of it. Report what changed and which checks passed.

This writing workflow does not authorize paid experiments, contacting teammates, or submitting the paper.
