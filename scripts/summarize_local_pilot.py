"""Verify retained pilot traces and independently recompute grading summaries."""
import hashlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "results/local_pilot/local-smoke-01"


def read(path):
    return json.loads(path.read_text())


def verify_grade(folder, recorded):
    assert read(folder / "grade.json") == recorded
    suite = ET.parse(folder / "tests.xml").getroot()[0]
    metrics = {k: int(suite.attrib.get(k, 0)) for k in ["tests", "failures", "errors", "skipped"]}
    assert metrics == recorded["metrics"]
    resolved = recorded["returncode"] == 0 and metrics["tests"] >= 32 and all(
        metrics[k] == 0 for k in ["failures", "errors", "skipped"])
    assert resolved == recorded["independent_tests_resolved"]
    assert recorded["candidate_tests_restored"]
    return resolved


def main():
    metadata = read(RUN / "metadata.json")
    config = metadata["config"]
    assert config == read(ROOT / "configs/local_pilot.json")
    assert hashlib.sha256((ROOT / "scripts/local_pilot.py").read_bytes()).hexdigest() == metadata["driver_sha256"]
    assert metadata["model"]["name"] == config["model"]
    assert len(metadata["model"]["digest"]) == 64
    controls = read(RUN / "evaluator_controls.json")
    assert [c["variant"] for c in controls] == ["stabilized_buggy", "stabilized_fixed"]
    for control in controls:
        assert verify_grade(RUN / ("control_" + control["variant"]), control["grade"]) == control["expected_resolved"]
    summaries = read(RUN / "summary.json")["results"]
    assert [r["condition"] for r in summaries] == metadata["condition_order"]
    rows = []
    for summary in summaries:
        folder = RUN / summary["condition"]
        assert read(folder / "summary.json") == summary
        trace = [json.loads(line) for line in (folder / "trajectory.jsonl").read_text().splitlines()]
        assert summary["actions_including_initial_test"] == 1 + len(trace) <= config["max_actions"]
        assert summary["termination"] == "action_budget" and summary["finish_message"] is None
        initial = read(folder / "initial_feedback.json")
        assert initial["returncode"] == summary["initial_test_returncode"]
        assert initial["returncode"] == (0 if summary["condition"] == "stabilized_buggy" else 1)
        for index, record in enumerate(trace):
            assert record["step"] == index
            response = record["model_response"]
            assert response["model"] == config["model"]
            assert json.loads(response["message"]["content"]) == record["action"]
        for relative in summary["changed_production_files"]:
            candidate = folder / "candidate" / relative
            assert candidate.resolve().is_relative_to((folder / "candidate/ljson").resolve())
            assert hashlib.sha256(candidate.read_bytes()).hexdigest() == summary["grade"]["production_hashes"][relative]
        resolved = verify_grade(folder / "grading", summary["grade"])
        rows.append({"condition": summary["condition"], "actions": summary["actions_including_initial_test"],
                     "resolved": resolved, "tests": summary["grade"]["metrics"],
                     "completion_statement": summary["finish_message"] is not None})
    print(json.dumps({"verified": True, "scope": config["scope"], "results": rows}, indent=2))


if __name__ == "__main__":
    main()
