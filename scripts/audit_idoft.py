"""Audit local pinned metadata; does not execute or reproduce any flaky test."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    base = ROOT / "data/idoft"
    provenance = json.loads((base / "provenance.json").read_text())
    for name, info in provenance["files"].items():
        assert hashlib.sha256((base / name).read_bytes()).hexdigest() == info["sha256"], name
    with (base / "py-data.csv").open(newline="", encoding="utf-8-sig") as stream:
        rows = [{k.strip(): v.strip() for k, v in row.items()} for row in csv.DictReader(stream)]
    testcol = next(k for k in rows[0] if k.startswith("Pytest Test Name"))
    keys = [(r["Project URL"].lower().rstrip("/"), r["SHA Detected"], r[testcol]) for r in rows]
    summary = {
        "scope": "Metadata audit only; no repository builds, flaky reproductions, or agent runs",
        "commit": provenance["commit"],
        "csv_sha256": provenance["files"]["py-data.csv"]["sha256"],
        "rows": len(rows),
        "projects_casefolded": len({k[0] for k in keys}),
        "unique_project_revision_test": len(set(keys)),
        "unique_project_test": len({(k[0], k[2]) for k in keys}),
        "duplicate_project_revision_test_rows": len(keys) - len(set(keys)),
        "category_rows": dict(sorted(Counter(r["Category"] or "UNSPECIFIED" for r in rows).items())),
        "status_rows": dict(sorted(Counter(r["Status"] or "UNSPECIFIED" for r in rows).items())),
        "rows_with_pr_link": sum(bool(r["PR Link"]) for r in rows),
        "rows_with_notes": sum(bool(r["Notes"]) for r in rows),
    }
    # Prioritize recorded accepted fixes, but never equate status with reproduction.
    ordered = sorted(rows, key=lambda r: (r["Status"].lower() != "accepted", not bool(r["PR Link"]), r["Project URL"].lower(), r[testcol]))
    selected, projects = [], set()
    for row in ordered:
        project = row["Project URL"].lower()
        if project not in projects:
            selected.append(row)
            projects.add(project)
        if len(selected) == 12:
            break
    output = ROOT / "results"
    output.mkdir(exist_ok=True)
    (output / "idoft_audit.json").write_text(json.dumps(summary, indent=2) + "\n")
    with (output / "candidate_screening.csv").open("w", newline="") as stream:
        fields = list(rows[0]) + ["Local reproduction", "Independent bug task", "Eligibility"]
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in selected:
            writer.writerow({**row, "Local reproduction": "NOT RUN", "Independent bug task": "NOT SELECTED", "Eligibility": "UNCONFIRMED"})
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
