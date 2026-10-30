# Random Red

CS593 project: how coding agents respond to flaky test feedback while repairing a separate deterministic defect.

**Current status (October 30, 2026):** a midpoint report, a pinned IDoFT metadata audit, a candidate screening queue, and a locally tested pass-to-fail pytest prototype. No natural flaky-test reproduction, agent experiment, or resolution-rate result is claimed.

## Report and project documents

- [Midpoint report PDF](output/pdf/random_red_midpoint.pdf)
- [Editable ACM LaTeX source](midpoint/random_red_midpoint.tex)
- [Plan and response to proposal feedback](PLAN.md)
- [Trajectory annotation codebook](docs/codebook.md)
- [Proposed experiment configuration](configs/study.json)
- [Repository agent guidance](AGENTS.md) and [reusable workflow skill](SKILL.md)

The two original PDFs are preserved at the repository root. The older project folder, now named `propoal/`, retains the original proposal source and an earlier PDF. The supplied feedback screenshot is preserved in `docs/proposal_feedback.png`. The assignment requests an ACM two-column PDF of at most eight pages, due November 1 at 11:59 PM. Review team authorship, content, and course requirements before submitting. Nothing has been submitted to the course system.

## Reproduce completed work

Use Python 3.10 or newer. The local checks were run with Python 3.12.14 and pytest 8.4.2.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python scripts/audit_idoft.py
.venv/bin/python -m pytest tests -q --junitxml=results/prototype_tests.xml
```

The audit works offline on the checked-in snapshot and verifies SHA-256 hashes before processing. It counts records, projects, categories, and statuses, and emits a deterministic twelve-project shortlist. `results/candidate_screening.csv` is **not** a runnable benchmark: its rows are explicitly unconfirmed. Rerunning the audit regenerates this screening queue; preserve completed manual screening in a separate file before regeneration.

Results:

- 1,618 metadata rows across 342 project URLs after case folding.
- 1,586 unique project/revision/test keys; excess rows can contain different categories.
- 69 rows with status `Accepted`; this is an upstream label, not a local reproduction result.
- 14 passing prototype checks; machine-readable output is in `results/prototype_tests.xml`.

## Injection prototype

Run from the repository root, with the project root on `PYTHONPATH` if testing a different checkout:

```sh
PYTHONPATH="$PWD" .venv/bin/python -m pytest \
  -p random_red.pytest_plugin \
  --rr-probability 0.20 \
  --rr-node 'path/to/test_file.py::test_name' \
  --rr-state /tmp/random-red-example.sqlite \
  --rr-run-id example-trajectory \
  --rr-seed 17 \
  path/to/test_file.py
```

Replace the example test path with an existing exact node ID. No tests are selected implicitly. Use a fresh run ID per trajectory and keep that ID, seed, probability, and node set fixed across its pytest commands. Keep the SQLite state outside the agent-editable checkout in a future protected harness. The example `/tmp` path alone does not enforce protection.

The plugin converts selected successful call-phase reports to explicit synthetic failures. It preserves genuine failures, skips, xfail behavior, and setup/teardown errors. An event counter persists across subprocesses, avoiding the same random decision on every command restart. Replaying from fresh state with the same identifiers reproduces draws. `--rr-probability 0` is the clean control and writes no state. Only serial pytest is supported. This changes outcomes; it does not reproduce a race, timeout, or order dependency. It does not yet mediate agent commands, implement retries, or protect grading tests.

## Build the report

Install [Tectonic](https://tectonic-typesetting.github.io/) or use an existing installation:

```sh
python3 scripts/build_report.py
```

The first build needs network access for the ACM template and fonts. Source uses the actual `acmart` class with `sigconf`, without custom margins or font substitutions. The build script checks successful output and the eight-page ceiling using `pdfinfo` when available. Render with `pdftoppm` and visually review each page after edits.

## Data attribution and provenance

The checked-in IDoFT CSV and upstream documentation come from [TestingResearchIllinois/idoft](https://github.com/TestingResearchIllinois/idoft), commit `4903dc9233eead4e4191c66f9ed0b14eea091052`. See `data/idoft/provenance.json` for exact raw URLs, retrieval time, sizes, and hashes. The data are third-party research material; this repository does not relicense them. Cite Wing Lam's International Dataset of Flaky Tests and the underlying iDFlakies work when using the data. The report cites the papers supporting its method and benchmark choices.

Repository: https://github.com/sashanksilwal/random-red
