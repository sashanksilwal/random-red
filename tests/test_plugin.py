"""Subprocess checks of observable pytest results, not just internal helpers."""
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def invoke(tmp_path, body, p, node="test_subject.py::test_target", run="study", state=None):
    (tmp_path / "test_subject.py").write_text(body)
    env = dict(os.environ, PYTHONPATH=str(ROOT), PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
    command = [sys.executable, "-m", "pytest", "-q", "-p", "random_red.pytest_plugin", "--rr-probability", str(p), "--rr-node", node, "--rr-state", str(state or tmp_path / "state.sqlite"), "--rr-run-id", run]
    return subprocess.run(command, cwd=tmp_path, env=env, capture_output=True, text=True)


def events(tmp_path):
    with sqlite3.connect(tmp_path / "state.sqlite") as db:
        return db.execute("SELECT attempt, original, draw, injected FROM events ORDER BY attempt").fetchall()


def test_zero_is_clean(tmp_path):
    r = invoke(tmp_path, "def test_target(): assert True\n", 0)
    assert r.returncode == 0, r.stdout + r.stderr
    assert not (tmp_path / "state.sqlite").exists()


def test_one_injects_only_selected_pass(tmp_path):
    r = invoke(tmp_path, "def test_target(): assert True\ndef test_other(): assert True\n", 1)
    assert r.returncode == 1 and "1 failed, 1 passed" in r.stdout
    assert "RandomRedInjectedFailure" in r.stdout
    assert events(tmp_path)[0][1:] == ("passed", events(tmp_path)[0][2], 1)


def test_real_failure_preserved(tmp_path):
    r = invoke(tmp_path, "def test_target(): assert False, 'REAL BUG'\n", 1)
    assert r.returncode == 1 and "REAL BUG" in r.stdout
    assert "RandomRedInjectedFailure" not in r.stdout
    assert events(tmp_path)[0][1] == "failed" and events(tmp_path)[0][3] == 0


@pytest.mark.parametrize("body,word", [
    ("import pytest\n@pytest.mark.skip\ndef test_target(): pass\n", "skipped"),
    ("import pytest\n@pytest.mark.xfail\ndef test_target(): assert False\n", "xfailed"),
    ("import pytest\n@pytest.mark.xfail\ndef test_target(): pass\n", "xpassed"),
    ("import pytest\n@pytest.fixture(autouse=True)\ndef setup(): raise RuntimeError('SETUP')\ndef test_target(): pass\n", "error"),
])
def test_special_outcomes_preserved(tmp_path, body, word):
    r = invoke(tmp_path, body, 1)
    assert word in r.stdout and "RandomRedInjectedFailure" not in r.stdout
    assert not (tmp_path / "state.sqlite").exists()


def test_teardown_error_preserved(tmp_path):
    body = "import pytest\n@pytest.fixture(autouse=True)\ndef setup():\n yield\n raise RuntimeError('TEARDOWN')\ndef test_target(): pass\n"
    r = invoke(tmp_path, body, 1)
    assert "TEARDOWN" in r.stdout and "error" in r.stdout


def test_process_restarts_advance_and_replay(tmp_path):
    body = "def test_target(): assert True\n"
    for _ in range(5):
        invoke(tmp_path, body, .5)
    first = events(tmp_path)
    assert [e[0] for e in first] == list(range(1, 6))
    (tmp_path / "state.sqlite").unlink()
    for _ in range(5):
        invoke(tmp_path, body, .5)
    assert events(tmp_path) == first


@pytest.mark.parametrize("p", [-.1, 1.1])
def test_invalid_probability(tmp_path, p):
    r = invoke(tmp_path, "def test_target(): pass\n", p)
    assert r.returncode == 4 and "between 0 and 1" in r.stderr


def test_unmatched_node_never_injects(tmp_path):
    r = invoke(tmp_path, "def test_target(): pass\n", 1, node="")
    # An empty exact ID matches no test; never accidentally inject the whole suite.
    assert r.returncode == 0


def test_missing_required_options(tmp_path):
    env = dict(os.environ, PYTHONPATH=str(ROOT), PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
    r = subprocess.run([sys.executable, "-m", "pytest", "-p", "random_red.pytest_plugin", "--rr-probability", "1"], cwd=tmp_path, env=env, capture_output=True, text=True)
    assert r.returncode == 4 and "requires --rr-node and --rr-state" in r.stderr


def test_reused_run_rejects_changed_settings(tmp_path):
    invoke(tmp_path, "def test_target(): pass\n", .2)
    r = invoke(tmp_path, "def test_target(): pass\n", .5)
    assert r.returncode != 0 and "different Random Red settings" in r.stdout + r.stderr
