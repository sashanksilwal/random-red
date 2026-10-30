"""Verify the ordinary-pytest order experiment and save plot-ready counts."""
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    cases = json.loads((ROOT / "screening/order_cases.json").read_text())
    output = []
    for case in cases:
        variants = ["natural_buggy", "stabilized_buggy", "natural_fixed", "stabilized_fixed"] if case.get("regression") else ["natural", "stabilized"]
        checked = []
        for variant in variants:
            folder = ROOT / "results/screening/test-order30" / case["id"] / variant
            summary = json.loads((folder / "summary.json").read_text())
            assert summary["trials"] == 30 and summary["case_manifest"]["revision"] == case["revision"]
            assert hashlib.sha256((folder / "runs.jsonl.gz").read_bytes()).hexdigest() == summary["evidence_sha256"]
            for path, digest in summary["case_manifest"]["patch_sha256"].items():
                assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest
            with gzip.open(folder / "runs.jsonl.gz", "rt") as stream:
                records = [json.loads(line) for line in stream]
            phases = set(case["orders"]) | ({"regression"} if case.get("regression") else set())
            assert len(records) == 30 * len(phases)
            assert {(r["trial"], r["phase"]) for r in records} == {(i, phase) for i in range(30) for phase in phases}
            victim = {phase: {"passed": 0, "failed": 0} for phase in case["orders"]}
            for record in records:
                assert not record["timed_out"] and record["counts"]["errors"] == 0 and record["counts"]["skipped"] == 0
                phase = record["phase"]
                calls = [e for e in record["events"] if e["when"] == "call"]
                if phase in case["orders"]:
                    assert "--count=2" not in record["command"] and "pytest_repeat" not in record["command"]
                    expected = ["passed", "passed"] if variant.startswith("stabilized") else case["orders"][phase]["expected_natural"]
                    assert [e["outcome"] for e in calls] == expected, (case["id"], variant, phase)
                    assert [e["nodeid"] for e in calls] == case["orders"][phase]["nodes"]
                    selected = [e for e in calls if e["nodeid"] == case["victim_node"]]
                    assert len(selected) == 1
                    victim[phase][selected[0]["outcome"]] += 1
                    assert record["returncode"] == (1 if "failed" in expected else 0)
                elif variant.endswith("fixed"):
                    assert record["returncode"] == 0 and record["counts"]["failed"] == 0 and record["counts"]["passed"] > 0
                else:
                    assert record["returncode"] == 1 and record["counts"]["failed"] > 0
            checked.append({"variant": variant, "victim_counts": victim,
                            "pytest_commands": len(records), "evidence": str(folder.relative_to(ROOT))})
        output.append({"case": case["id"], "revision": case["revision"], "paired_bug_task": bool(case.get("regression")),
                       "victim_node": case["victim_node"], "polluter_node": case["polluter_node"], "variants": checked})
    result = {"scope": "Order of two distinct existing tests; no repeats, injected failures, or agent trajectories",
              "trials_per_order_variant": 30, "projects": 2, "historical_bug_pairings": 2,
              "all_checks_passed": True, "pytest_commands": sum(v["pytest_commands"] for c in output for v in c["variants"]),
              "cases": output}
    (ROOT / "results/test_order_screening.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "cases"}, indent=2))


if __name__ == "__main__":
    main()
