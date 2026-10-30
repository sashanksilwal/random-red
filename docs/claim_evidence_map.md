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
| Evidence verification rejects common invalid records | `tests/test_screening_evidence.py`, `results/local_tests.xml` | Four evidence checks; the complete suite also includes four spending-boundary checks, for twenty-two checks total |
| Local inference, tools, and independent grading execute | `results/local_pilot/local-smoke-01/`, `scripts/summarize_local_pilot.py` | Two budget-limited runs; neither solves the issue; evaluator controls distinguish buggy and fixed code |
| A paid model can use the controlled ljson task pipeline | `results/perplexity_pilot/`, `results/perplexity_pilot_summary.json`, cost ledger | Small pilot across two bugs sharing one project/mechanism; descriptive paired outcomes only |
| Flaky feedback changes coding-agent resolution or behavior in general | Main comparison incomplete | The pilots cannot estimate a general causal effect |
| Warnings or reruns improve coding-agent performance | No completed evidence yet | Planned comparison; a passing rerun alone is not proof of a correct patch |

Run `python3 scripts/summarize_screening.py` and `python3 scripts/summarize_orders.py` to verify the retained evidence. All repeated trials use controlled history or order; do not reinterpret the pass/fail counts as independent draws at a natural failure probability.
