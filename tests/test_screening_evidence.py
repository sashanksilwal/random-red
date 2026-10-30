"""Check that screening validation rejects misleading or damaged evidence."""
import gzip
import hashlib
import json

import pytest

import scripts.summarize_screening as screening
from scripts.summarize_screening import verify_variant


@pytest.fixture(autouse=True)
def isolated_evidence_root(monkeypatch, tmp_path):
    monkeypatch.setattr(screening, "ROOT", tmp_path.parent)


def fixture_evidence(tmp_path, outcomes, *, phase="flake", errors=0, code=1):
    case = {"id": "example", "revision": "pinned", "stabilization_patch": "unused", "regression": None}
    records = [{"trial": 0, "phase": phase, "timed_out": False, "returncode": code,
                "counts": {"passed": outcomes.count("passed"), "failed": outcomes.count("failed"), "skipped": 0, "errors": errors},
                "events": [{"when": "call", "outcome": o} for o in outcomes]}]
    raw = tmp_path / "runs.jsonl.gz"
    with gzip.open(raw, "wt") as stream:
        stream.write(json.dumps(records[0]) + "\n")
    summary = {"case": "example", "variant": "natural", "trials": 1,
               "case_manifest": {"revision": "pinned", "applied_patches": [], "patch_sha256": {}},
               "aggregate_call_outcomes": {"flake": records[0]["counts"]},
               "evidence_sha256": hashlib.sha256(raw.read_bytes()).hexdigest()}
    (tmp_path / "summary.json").write_text(json.dumps(summary))
    return case


def test_failure_then_pass_does_not_validate_documented_sequence(tmp_path):
    case = fixture_evidence(tmp_path, ["failed", "passed"])
    assert not verify_variant(tmp_path, case, "natural", 1)["passed_all_checks"]


def test_setup_errors_cannot_validate_natural_flakiness(tmp_path):
    case = fixture_evidence(tmp_path, ["passed", "failed"], errors=1)
    assert not verify_variant(tmp_path, case, "natural", 1)["passed_all_checks"]


def test_tampered_compressed_evidence_is_rejected(tmp_path):
    case = fixture_evidence(tmp_path, ["passed", "failed"])
    with (tmp_path / "runs.jsonl.gz").open("ab") as stream:
        stream.write(b"tampered")
    with pytest.raises(AssertionError):
        verify_variant(tmp_path, case, "natural", 1)


def test_missing_trials_are_rejected(tmp_path):
    case = fixture_evidence(tmp_path, ["passed", "failed"])
    with pytest.raises(AssertionError):
        verify_variant(tmp_path, case, "natural", 30)
