"""Run a bounded Perplexity pilot; reserve cost before every HTTP request."""
import argparse
import fcntl
import hashlib
import json
import os
import random
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

from local_pilot import SYSTEM, SCHEMA, execute_tool, production_files, grade
from run_screening import ROOT, prepare

ISSUES = {
    "ljson-empty-order": "Fix ljson.slapdash.mem.Table.empty(). It should return a Table with an empty documents list and document_count equal to zero, but currently raises. Preserve existing behavior elsewhere. Reproduction: from ljson.slapdash.mem import Table; table = Table.empty().",
    "ljson-construction-order": "Concrete slapdash tables cannot be constructed. Restore construction of ljson.slapdash.mem.Table from a SlapdashHeader and a list of documents, preserving those documents and the correct document_count. Check class-method behavior and preserve existing public functionality. Reproduction: from ljson.slapdash.mem import Table; from ljson.slapdash.generic import SlapdashHeader; table = Table(SlapdashHeader({}), [{'name': 'example'}]).",
}


class BudgetStop(Exception):
    pass


def key_from_local():
    key = os.environ.get("PERPLEXITY_API_KEY", "")
    if not key:
        for line in (ROOT / ".env.local").read_text().splitlines():
            if line.startswith("PERPLEXITY_API_KEY="):
                key = line.split("=", 1)[1].strip().strip("\"'")
    if not key:
        raise ValueError("PERPLEXITY_API_KEY is empty")
    return key


class Client:
    def __init__(self, config):
        self.config = config
        self.key = key_from_local()
        # A shared ledger, outside evidence directories, covers all paid runs.
        self.ledger = ROOT / "results/perplexity_budget.json"
        self.lock = (ROOT / "tmp/perplexity-budget.lock").open("w")
        fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.records = json.loads(self.ledger.read_text()) if self.ledger.exists() else []

    def save(self):
        temporary = self.ledger.with_suffix(".tmp")
        temporary.write_text(json.dumps(self.records, indent=2) + "\n")
        temporary.replace(self.ledger)

    def chat(self, messages, label):
        config = self.config
        payload = {"model": config["model"], "input": messages,
                   "tools": [], "max_steps": 1, "store": False,
                   "max_output_tokens": config["max_output_tokens"],
                   "temperature": config["temperature"],
                   "response_format": {"type": "json_schema", "json_schema": {"name": "action", "schema": SCHEMA}}}
        encoded = json.dumps(payload).encode()
        if len(json.dumps(messages).encode()) > config["max_history_utf8_bytes"]:
            raise BudgetStop("History byte limit reached")
        # Two tokens per UTF-8 payload byte plus 4096 tokens of overhead is a
        # conservative allowance; output is capped, tools/search are disabled.
        reserved = ((2 * len(encoded) + 4096) * config["input_reservation_rate_per_million"] +
                    config["max_output_tokens"] * config["output_rate_per_million"]) / 1_000_000
        spent = sum(r["charged_or_reserved_usd"] for r in self.records)
        if spent + reserved > config["operational_budget_usd"]:
            raise BudgetStop("Spend reservation would exceed operational cap")
        record = {"label": label, "reserved_usd": reserved, "charged_or_reserved_usd": reserved,
                  "state": "reserved", "request_sha256": hashlib.sha256(encoded).hexdigest()}
        self.records.append(record)
        self.save()
        request = urllib.request.Request(config["endpoint"], data=encoded,
                                         headers={"Authorization": "Bearer " + self.key, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=config["request_timeout_seconds"]) as response:
                result = json.load(response)
        except Exception as error:
            # No automatic retry. An uncertain charge keeps the full reservation.
            record["state"] = "uncertain_charge"
            record["error_type"] = type(error).__name__
            self.save()
            raise RuntimeError("Provider request failed; reservation retained; " + type(error).__name__ +
                               (" HTTP " + str(error.code) if isinstance(error, urllib.error.HTTPError) else "")) from None
        cost = result.get("usage", {}).get("cost", {})
        actual = cost.get("total_cost")
        if cost.get("currency") != "USD" or not isinstance(actual, (int, float)) or actual < 0 or actual > reserved:
            record["state"] = "unverified_cost"
            self.save()
            raise BudgetStop("Provider cost missing or exceeds conservative reservation")
        record.update(state="reported", charged_or_reserved_usd=actual, response_id=result.get("id"), usage=result.get("usage"))
        self.save()
        text = "".join(part.get("text", "") for item in result.get("output", []) if item.get("type") == "message"
                       for part in item.get("content", []) if part.get("type") == "output_text")
        return json.loads(text), result


def trajectory(case, condition, repetition, config, client, output, image):
    name = f"{case['id']}-{condition}-r{repetition}"
    folder = output / name
    folder.mkdir()
    source = prepare(case, condition, output.name + "-" + name)
    tree = source / "tree"
    (tree / "rr_regression_test.py").unlink()
    original = production_files(tree)
    container = "rr-pplx-" + hashlib.sha256(str(folder).encode()).hexdigest()[:12]
    subprocess.run(["docker", "run", "-d", "--name", container, "--network", "none", "--read-only",
                    "--cap-drop=ALL", "--security-opt=no-new-privileges", "--memory=1g", "--cpus=1", "--pids-limit=128",
                    "--tmpfs", "/tmp:rw,exec,size=256m", "--mount", f"type=bind,source={tree},target=/work", image,
                    "sleep", "infinity"], capture_output=True, check=True)
    started = time.monotonic()
    trace = []
    termination = "action_budget"
    finish = None
    try:
        initial = execute_tool(container, {"action": "run_tests", "nodes": case["orders"]["failing_order"]["nodes"]})
        (folder / "initial_feedback.json").write_text(json.dumps(initial, indent=2) + "\n")
        base = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": ISSUES[case["id"]] +
                "\nAn initial test command has already run. Investigate relevant failures and validate your repair.\n" + json.dumps(initial)}]
        history = []
        with (folder / "trajectory.jsonl").open("w") as log:
            for step in range(config["max_actions"] - 1):
                if time.monotonic() - started >= config["max_wall_seconds"]:
                    termination = "wall_budget"
                    break
                messages = base + history[-8:]
                try:
                    action, response = client.chat(messages, name + f"-step{step}")
                except Exception as error:
                    termination = "budget_stop" if isinstance(error, BudgetStop) else "model_or_protocol_error"
                    log.write(json.dumps({"step": step, "error": str(error), "termination": termination}) + "\n")
                    break
                if action["action"] == "finish":
                    finish = action.get("message")
                    result = {"finished": True}
                    termination = "model_finish"
                else:
                    result = execute_tool(container, action)
                record = {"step": step, "action": action, "result": result, "model_messages": messages,
                          "model_response": response}
                log.write(json.dumps(record) + "\n")
                log.flush()
                trace.append(record)
                history += [{"role": "assistant", "content": json.dumps(action)},
                            {"role": "user", "content": "Tool result:\n" + json.dumps(result)}]
                print(name, step + 1, action["action"], flush=True)
                if finish is not None:
                    break
        files = production_files(tree)
        changed = sorted(p for p in set(original) | set(files) if original.get(p) != files.get(p))
        for relative in changed:
            if relative in files:
                dest = folder / "candidate" / relative
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(files[relative])
        grading = grade(case, files, output.name + "-grade-" + name, folder / "grading", image)
        summary = {"name": name, "case": case["id"], "condition": condition, "repetition": repetition,
                   "termination": termination, "finish_message": finish, "actions_including_initial_test": 1 + len(trace),
                   "seconds": time.monotonic() - started, "changed_production_files": changed,
                   "initial_test_returncode": initial.get("returncode"), "grade": grading}
        (folder / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        return summary
    finally:
        subprocess.run(["docker", "rm", "-f", container], capture_output=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-name", required=True)
    args = parser.parse_args()
    if not args.run_name.replace("-", "").isalnum():
        raise SystemExit("Use a simple run name")
    config = json.loads((ROOT / "configs/perplexity_pilot.json").read_text())
    output = ROOT / "results/perplexity_pilot" / args.run_name
    output.mkdir(parents=True, exist_ok=False)
    client = Client(config)
    image = subprocess.check_output(["docker", "image", "inspect", config["image"], "--format", "{{.Id}}"], text=True).strip()
    cases = {c["id"]: c for c in json.loads((ROOT / "screening/order_cases.json").read_text())}
    schedule = []
    for repetition in range(1, config["repetitions"] + 1):
        for case_id in config["cases"]:
            conditions = list(config["conditions"])
            random.Random(config["ordering_seed"] + repetition + len(schedule)).shuffle(conditions)
            schedule += [{"case": case_id, "condition": c, "repetition": repetition} for c in conditions]
    metadata = {"config": config, "schedule": schedule, "image_id": image,
                "driver_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "shared_driver_sha256": hashlib.sha256((ROOT / "scripts/local_pilot.py").read_bytes()).hexdigest(),
                "system_prompt_sha256": hashlib.sha256(SYSTEM.encode()).hexdigest(), "issues": ISSUES,
                "initial_ledger_entries": len(client.records)}
    (output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    controls = []
    for case_id in config["cases"]:
        case = cases[case_id]
        for variant, expected in [("stabilized_buggy", False), ("stabilized_fixed", True)]:
            name = case_id + "-" + variant
            prepared = prepare(case, variant, output.name + "-control-" + name)
            result = grade(case, production_files(prepared / "tree"), output.name + "-grade-control-" + name,
                           output / ("control-" + name), image)
            controls.append({"case": case_id, "variant": variant, "expected_resolved": expected, "grade": result})
            if result["independent_tests_resolved"] != expected:
                raise SystemExit("Evaluator control failed")
    (output / "evaluator_controls.json").write_text(json.dumps(controls, indent=2) + "\n")
    results = []
    for item in schedule:
        result = trajectory(cases[item["case"]], item["condition"], item["repetition"], config, client, output, image)
        results.append(result)
        (output / "summary.json").write_text(json.dumps({"scope": config["scope"], "results": results}, indent=2) + "\n")
        if result["termination"] in ("budget_stop", "model_or_protocol_error"):
            print("Stopped; retained partial evidence and budget ledger", flush=True)
            break
    print(json.dumps({"completed": len(results), "resolved": sum(r["grade"]["independent_tests_resolved"] for r in results),
                      "charged_or_reserved_usd": sum(r["charged_or_reserved_usd"] for r in client.records)}, indent=2))


if __name__ == "__main__":
    main()
