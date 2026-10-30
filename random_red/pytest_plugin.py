"""Opt-in, pass-to-fail outcome noise. This does not simulate a root cause.

Keep the SQLite file outside the agent checkout. Use a fresh run ID per agent
trajectory, and the same run ID across that trajectory's pytest subprocesses.
Only serial pytest execution is supported by this prototype.
"""
import hashlib
import json
import sqlite3
from pathlib import Path

import pytest


def pytest_addoption(parser):
    group = parser.getgroup("random-red")
    group.addoption("--rr-probability", type=float, default=0.0)
    group.addoption("--rr-node", action="append", default=[], help="Exact node ID; repeatable")
    group.addoption("--rr-state", help="Persistent SQLite file outside agent checkout")
    group.addoption("--rr-run-id", default="default")
    group.addoption("--rr-seed", default="0")


def pytest_configure(config):
    p = config.getoption("--rr-probability")
    if not 0 <= p <= 1:
        raise pytest.UsageError("--rr-probability must be between 0 and 1")
    if p > 0:
        if not config.getoption("--rr-node") or not config.getoption("--rr-state"):
            raise pytest.UsageError("injection requires --rr-node and --rr-state")
        if getattr(config.option, "numprocesses", 0) not in (0, None):
            raise pytest.UsageError("Random Red prototype supports serial pytest only")


def _record(config, nodeid, original):
    path = Path(config.getoption("--rr-state"))
    path.parent.mkdir(parents=True, exist_ok=True)
    run_id = config.getoption("--rr-run-id")
    seed = config.getoption("--rr-seed")
    p = config.getoption("--rr-probability")
    settings = json.dumps({"p": p, "seed": seed, "nodes": sorted(config.getoption("--rr-node"))})
    with sqlite3.connect(path, timeout=30) as db:
        db.execute("CREATE TABLE IF NOT EXISTS runs (run_id TEXT PRIMARY KEY, settings TEXT)")
        db.execute("""CREATE TABLE IF NOT EXISTS events (
            run_id TEXT, nodeid TEXT, attempt INTEGER, original TEXT,
            draw REAL, injected INTEGER, PRIMARY KEY (run_id, nodeid, attempt))""")
        db.execute("BEGIN IMMEDIATE")
        existing = db.execute("SELECT settings FROM runs WHERE run_id=?", (run_id,)).fetchone()
        if existing and existing[0] != settings:
            raise pytest.UsageError("run ID reused with different Random Red settings")
        db.execute("INSERT OR IGNORE INTO runs VALUES (?, ?)", (run_id, settings))
        attempt = db.execute("SELECT COALESCE(MAX(attempt), 0)+1 FROM events WHERE run_id=? AND nodeid=?", (run_id, nodeid)).fetchone()[0]
        key = json.dumps([seed, run_id, nodeid, attempt], separators=(",", ":")).encode()
        draw = (int.from_bytes(hashlib.sha256(key).digest()[:8], "big") >> 11) / 2**53
        injected = original == "passed" and draw < p
        db.execute("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?)", (run_id, nodeid, attempt, original, draw, int(injected)))
    return injected


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    config = item.config
    if config.getoption("--rr-probability") == 0 or report.when != "call":
        return
    if item.nodeid not in config.getoption("--rr-node"):
        return
    # Preserve skips and all xfail semantics. Setup/teardown reports are untouched.
    if report.skipped or hasattr(report, "wasxfail") or item.get_closest_marker("xfail"):
        return
    if _record(config, item.nodeid, report.outcome):
        report.outcome = "failed"
        report.longrepr = "RandomRedInjectedFailure: controlled pass-to-fail outcome noise"
