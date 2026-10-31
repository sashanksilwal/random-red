"""Run fresh-copy characterization trials, retaining complete subprocess output."""
import argparse
import gzip
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", required=True)
    parser.add_argument("--variant", required=True)
    parser.add_argument("--trials", type=int, default=30)
    parser.add_argument("--mode", choices=["targeted", "full-suite", "order"], default="targeted")
    parser.add_argument("--benchmark", action="store_true")
    args = parser.parse_args()
    case = json.loads(Path("/source/case.json").read_text())
    output = Path("/evidence")
    output.mkdir(exist_ok=True)
    orders = case.get("orders", {}) if args.mode == "order" else {}
    phases = ["full-suite"] if args.mode == "full-suite" else (list(orders) if orders else ["flake"]) + (["regression"] if case.get("regression") else [])
    aggregates = {phase: {"passed": 0, "failed": 0, "skipped": 0, "errors": 0} for phase in phases}
    executions = []
    with gzip.open(output / "runs.jsonl.gz", "wt", encoding="utf-8") as log:
        for trial in range(args.trials):
            for phase in phases:
                workspace = Path("/work/current")
                if workspace.exists():
                    shutil.rmtree(workspace)
                shutil.copytree("/source/tree", workspace)
                event_path = Path("/tmp/events.jsonl")
                if event_path.exists():
                    event_path.unlink()
                command = [sys.executable, "-m", "pytest", "-p", "record_outcomes", "-o", "addopts=", "-q"]
                if phase in orders:
                    command += orders[phase]["nodes"]
                elif phase == "flake":
                    command += ["-p", "pytest_repeat", "--count=2", case["flake_node"]]
                elif phase == "regression":
                    command += ["rr_regression_test.py"]
                else:
                    # Honor the project's own suite options, including Parso doctests.
                    command = [sys.executable, "-m", "pytest", "-p", "record_outcomes", "-q"]
                    command += ["--maxfail=20"] + case.get("suite_options", [])
                    if args.benchmark:
                        command += ["-p", "pytest_benchmark.plugin", "--benchmark-disable"]
                env = dict(os.environ, RR_SCREENING_EVENTS=str(event_path),
                           PYTHONPATH=str(workspace) + ":/harness")
                start = time.monotonic()
                timed_out = False
                try:
                    result = subprocess.run(command, cwd=workspace, env=env,
                                            capture_output=True, text=True, timeout=120 if phase == "full-suite" else 30)
                    code, stdout, stderr = result.returncode, result.stdout, result.stderr
                except subprocess.TimeoutExpired as exc:
                    code, stdout, stderr, timed_out = 124, str(exc.stdout), str(exc.stderr), True
                events = [json.loads(line) for line in event_path.read_text().splitlines()] if event_path.exists() else []
                counts = {"passed": 0, "failed": 0, "skipped": 0, "errors": 0}
                for event in events:
                    if event["when"] == "call":
                        counts[event["outcome"]] += 1
                    elif event["outcome"] == "failed":
                        counts["errors"] += 1
                if timed_out or code not in (0, 1) or not events:
                    counts["errors"] += 1
                record = {"trial": trial, "phase": phase, "returncode": code,
                          "timed_out": timed_out, "seconds": time.monotonic() - start,
                          "command": command, "counts": counts, "events": events,
                          "stdout": stdout, "stderr": stderr}
                log.write(json.dumps(record) + "\n")
                executions.append({k: record[k] for k in ["trial", "phase", "returncode", "timed_out", "counts"]})
                for key, value in counts.items():
                    aggregates[phase][key] += value
    summary = {"case": args.case, "variant": args.variant, "trials": args.trials, "mode": args.mode,
               "python": sys.version, "platform": platform.platform(),
               "case_manifest": case, "aggregate_call_outcomes": aggregates,
               "executions": executions,
               "evidence_sha256": hashlib.sha256((output / "runs.jsonl.gz").read_bytes()).hexdigest(),
               "environment": subprocess.check_output([sys.executable, "-m", "pip", "freeze"], text=True).splitlines()}
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"case": args.case, "variant": args.variant, "trials": args.trials,
                      "outcomes": aggregates}))


if __name__ == "__main__":
    main()
