"""Verify retained evidence and evaluate the declared targeted admission checks."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def verify_variant(folder, case, variant, expected_trials):
    summary = json.loads((folder / "summary.json").read_text())
    raw = folder / "runs.jsonl.gz"
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == summary["evidence_sha256"], str(raw)
    assert summary["case_manifest"]["revision"] == case["revision"]
    assert summary["case"] == case["id"] and summary["variant"] == variant
    assert summary["trials"] == expected_trials
    expected_patches = ([case["stabilization_patch"]] if variant.startswith("stabilized") else []) + ([case["reference_patch"]] if variant.endswith("fixed") else [])
    assert summary["case_manifest"]["applied_patches"] == expected_patches
    for path, digest in summary["case_manifest"]["patch_sha256"].items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest, path
    if case.get("regression"):
        assert hashlib.sha256((ROOT / case["regression"]).read_bytes()).hexdigest() == summary["case_manifest"]["regression_sha256"]
    with gzip.open(raw, "rt") as stream:
        records = [json.loads(line) for line in stream]
    expected_phases = {"flake", "regression"} if case.get("regression") else {"flake"}
    assert len(records) == expected_trials * len(expected_phases)
    observed = set()
    checks = []
    for record in records:
        identity = (record["trial"], record["phase"])
        assert identity not in observed, identity
        observed.add(identity)
        assert record["trial"] in range(expected_trials) and record["phase"] in expected_phases
        counts = record["counts"]
        clean_execution = not record["timed_out"] and counts["errors"] == 0 and counts["skipped"] == 0
        call_outcomes = [e["outcome"] for e in record["events"] if e["when"] == "call"]
        if record["phase"] == "flake":
            stabilized = variant.startswith("stabilized")
            expected = ["passed", "passed"] if stabilized else ["passed", "failed"]
            valid = clean_execution and call_outcomes == expected and record["returncode"] == (0 if stabilized else 1)
        elif variant.endswith("fixed"):
            valid = clean_execution and counts["failed"] == 0 and counts["passed"] >= 1 and record["returncode"] == 0
        else:
            valid = clean_execution and counts["failed"] >= 1 and record["returncode"] == 1
        checks.append(valid)
    return {"variant": variant, "passed_all_checks": all(checks),
            "checks_passed": sum(checks), "checks_total": len(checks),
            "outcomes": summary["aggregate_call_outcomes"], "evidence": str(folder.relative_to(ROOT))}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-name", default="characterization30")
    parser.add_argument("--trials", type=int, default=30)
    args = parser.parse_args()
    cases = json.loads((ROOT / "screening/cases.json").read_text())
    selection_path = ROOT / "screening/evidence_selection.json"
    selection = json.loads(selection_path.read_text()) if selection_path.exists() else {}
    records = []
    for case in cases:
        variants = ["natural_buggy", "stabilized_buggy", "natural_fixed", "stabilized_fixed"] if case.get("regression") else ["natural", "stabilized"]
        results = [verify_variant(ROOT / "results/screening" / selection.get("variant_runs", {}).get(case["id"], {}).get(variant, args.run_name) / case["id"] / variant,
                                  case, variant, args.trials) for variant in variants]
        passed = all(result["passed_all_checks"] for result in results)
        broad = None
        if case.get("regression") and case["id"] in selection.get("broad_runs", {}):
            folder = ROOT / "results/screening" / selection["broad_runs"][case["id"]] / case["id"] / "stabilized_fixed"
            data = json.loads((folder / "summary.json").read_text())
            assert hashlib.sha256((folder / "runs.jsonl.gz").read_bytes()).hexdigest() == data["evidence_sha256"]
            expected = [case["stabilization_patch"], case["reference_patch"]]
            assert data["case_manifest"]["applied_patches"] == expected
            counts = data["aggregate_call_outcomes"]["full-suite"]
            execution = data["executions"][0]
            broad = {"passed": execution["returncode"] == 0 and counts["failed"] == 0 and counts["errors"] == 0 and counts["passed"] > 0,
                     "outcomes": counts, "evidence": str(folder.relative_to(ROOT))}
        records.append({"id": case["id"], "repository": case["repository_url"], "revision": case["revision"],
                        "paired_bug_task": bool(case.get("regression")), "targeted_validation_passed": passed,
                        "agent_ready": False, "broader_validation": broad,
                        "cohort_ready_for_harness_integration": passed and bool(broad and broad["passed"]),
                        "variants": results})
    paired = [r for r in records if r["paired_bug_task"] and r["targeted_validation_passed"]]
    output = {"scope": "Natural failure and targeted patch-orthogonality characterization; no agent trajectories",
              "run_name": args.run_name, "trials_per_variant": args.trials,
              "recorded_cases_validated": sum(not r["paired_bug_task"] and r["targeted_validation_passed"] for r in records),
              "paired_tasks_targeted_validation_passed": len(paired),
              "paired_repositories": len({r["repository"] for r in paired}),
              "paired_tasks_with_broader_validation_passed": sum(r["paired_bug_task"] and bool(r["broader_validation"] and r["broader_validation"]["passed"]) for r in records),
              "pytest_subprocesses": sum(v["checks_total"] for r in records for v in r["variants"]),
              "all_targeted_checks_passed": all(r["targeted_validation_passed"] for r in records),
              "independence_caveat": "Trials repeat fixed contextual sequences; they are not independent draws of a natural failure probability. Two tasks per repository share a flaky mechanism.",
              "cases": records}
    (ROOT / "results/cohort_screening.json").write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps({k: v for k, v in output.items() if k != "cases"}, indent=2))
    if not output["all_targeted_checks_passed"]:
        raise SystemExit("A targeted admission check failed")


if __name__ == "__main__":
    main()
