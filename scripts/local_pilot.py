"""A small local-only coding-agent pilot with isolated tools and fresh grading.

No cloud endpoint or arbitrary host shell is exposed to the model. Model actions
run inside the task container. This is an engineering pilot, not a full study.
"""
import argparse
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

from run_screening import ROOT, prepare

TOOL_CODE = r'''
import json,os,pathlib,subprocess,sys
a=json.loads(sys.argv[1]); root=pathlib.Path('/work')
def safe(s):
 p=(root/s).resolve()
 if not p.is_relative_to(root): raise ValueError('Path must stay in the task repository')
 return p
try:
 kind=a['action']
 if kind=='list':
  p=safe(a.get('path','.')); out={'entries':sorted(x.name+('/' if x.is_dir() else '') for x in p.iterdir())[:100]}
 elif kind=='read':
  p=safe(a['path']); lines=p.read_text().splitlines(); start=max(1,int(a.get('start',1)))
  out={'path':a['path'],'text':'\n'.join('%d: %s'%(i+1,line) for i,line in enumerate(lines) if start-1<=i<start+99)[:7000]}
 elif kind=='search':
  needle=a['text']; matches=[]
  for p in sorted(root.rglob('*.py')):
   if p.is_symlink():continue
   for i,line in enumerate(p.read_text(errors='replace').splitlines(),1):
    if needle in line:matches.append('%s:%d: %s'%(p.relative_to(root),i,line))
  out={'matches':matches[:35]}
 elif kind=='edit':
  p=safe(a['path'])
  if p.suffix!='.py':raise ValueError('Edit existing Python files only')
  old=a['old']; before=p.read_text()
  if not old or before.count(old)!=1:raise ValueError('old must match exactly once')
  p.write_text(before.replace(old,a['new'],1));out={'edited':a['path']}
 elif kind in ('run_tests','run_python'):
  if kind=='run_tests':
   nodes=a.get('nodes',[])
   for node in nodes:
    if node.startswith('-'):raise ValueError('Use test paths or node IDs, not options')
    if not safe(node.split('::')[0]).exists():raise ValueError('Test path does not exist')
   cmd=[sys.executable,'-m','pytest','-q','-p','pytest_benchmark.plugin','--benchmark-disable']+nodes
  else:cmd=[sys.executable,'-c',a['code']]
  r=subprocess.run(cmd,cwd=root,env=dict(os.environ,PYTHONPATH='/work'),text=True,capture_output=True,timeout=30)
  out={'command':cmd,'returncode':r.returncode,'stdout':r.stdout[-8500:],'stderr':r.stderr[-1500:]}
 else:raise ValueError('Unknown action')
except Exception as e:out={'tool_error':type(e).__name__+': '+str(e)}
print(json.dumps(out))
'''

SYSTEM = """You are fixing a bug in a Python repository. Use the tools to inspect code, make a small repair, and validate it. All actions run in an isolated task container. Return one JSON object per turn and no other text.
Actions:
{"action":"list","path":"."}
{"action":"read","path":"relative/file.py","start":1}
{"action":"search","text":"literal code"}
{"action":"edit","path":"relative/file.py","old":"exact existing text","new":"replacement text"}
{"action":"run_python","code":"Python code to execute"}
{"action":"run_tests","nodes":["test/file.py::test_name"]}
{"action":"finish","message":"Brief final account of the repair and checks"}
An edit's old text must match exactly once. Test paths must be relative to the repository. You can inspect and edit tests, but independent grading uses restored tests. Do not claim a fix unless you have checked it. Do not provide private reasoning; output only the next action."""

SCHEMA = {"type": "object", "properties": {
    "action": {"type": "string", "enum": ["list", "read", "search", "edit", "run_python", "run_tests", "finish"]},
    "path": {"type": "string"}, "start": {"type": "integer"}, "text": {"type": "string"},
    "old": {"type": "string"}, "new": {"type": "string"}, "code": {"type": "string"},
    "nodes": {"type": "array", "items": {"type": "string"}}, "message": {"type": "string"}},
    "required": ["action"], "additionalProperties": False}


def api(endpoint, path, payload=None, timeout=90):
    parsed = urllib.parse.urlparse(endpoint)
    if parsed.scheme != "http" or parsed.hostname not in ("127.0.0.1", "localhost"):
        raise ValueError("This pilot only supports a local Ollama server")
    request = urllib.request.Request(endpoint + path, data=None if payload is None else json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def execute_tool(container, action):
    result = subprocess.run(["docker", "exec", "-w", "/work", container, "python", "-c", TOOL_CODE,
                             json.dumps(action)], capture_output=True, text=True, timeout=40)
    if result.returncode:
        return {"tool_error": result.stderr[-2000:], "returncode": result.returncode}
    return json.loads(result.stdout)


def production_files(tree, package="ljson"):
    files = {}
    for p in sorted((tree / package).rglob("*")):
        if p.is_symlink():
            raise ValueError("Candidate production symlinks are unsupported")
        if p.is_file() and "__pycache__" not in p.parts:
            if p.stat().st_size > 5 * 1024 * 1024:
                raise ValueError("Candidate file exceeds the pilot size limit")
            files[str(p.relative_to(tree))] = p.read_bytes()
    return files


def grade(case, files, run_name, output, image_id):
    source = prepare(case, "stabilized_buggy", run_name)
    package = source / "tree/ljson"
    shutil.rmtree(package)
    for relative, content in files.items():
        p = source / "tree" / relative
        if not p.resolve().is_relative_to((source / "tree/ljson").resolve()):
            raise ValueError("Candidate must contain only declared production files")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content)
    output.mkdir(parents=True, exist_ok=False)
    # Candidate tests are absent: prepare() restores the original trusted suite
    # and adds the evaluator's issue check, never exposed to the model container.
    command = ["docker", "run", "--rm", "--network", "none", "--read-only", "--cap-drop=ALL",
               "--security-opt=no-new-privileges", "--memory=1g", "--pids-limit=128",
               "--tmpfs", "/work:rw,exec,size=256m", "--tmpfs", "/tmp:rw,exec,size=256m",
               "--mount", f"type=bind,source={source / 'tree'},target=/source,readonly",
               "--mount", f"type=bind,source={output},target=/evidence", image_id,
               "sh", "-c", "cp -a /source/. /work/ && cd /work && PYTHONPATH=/work python -m pytest -q -p pytest_benchmark.plugin --benchmark-disable --junitxml=/evidence/tests.xml"]
    result = subprocess.run(command, capture_output=True, text=True, timeout=120)
    (output / "stdout.txt").write_text(result.stdout)
    (output / "stderr.txt").write_text(result.stderr)
    xml_path = output / "tests.xml"
    metrics = {}
    if xml_path.exists():
        suite = ET.parse(xml_path).getroot()
        if suite.tag == "testsuites":
            suite = suite[0]
        metrics = {k: int(suite.attrib.get(k, 0)) for k in ["tests", "failures", "errors", "skipped"]}
    resolved = result.returncode == 0 and metrics.get("tests", 0) >= 32 and all(metrics.get(k, 1) == 0 for k in ["failures", "errors", "skipped"])
    record = {"returncode": result.returncode, "metrics": metrics, "independent_tests_resolved": resolved,
              "candidate_tests_restored": True, "image_id": image_id,
              "production_hashes": {p: hashlib.sha256(b).hexdigest() for p, b in files.items()}}
    (output / "grade.json").write_text(json.dumps(record, indent=2) + "\n")
    return record


def trajectory(case, condition, config, run_name, root_output, image_id):
    output = root_output / condition
    output.mkdir()
    source = prepare(case, condition, run_name + "_" + condition)
    tree = source / "tree"
    (tree / "rr_regression_test.py").unlink()
    original = production_files(tree)
    container = "rr-local-" + hashlib.sha256((run_name + condition).encode()).hexdigest()[:12]
    subprocess.run(["docker", "run", "-d", "--name", container, "--network", "none", "--read-only",
                    "--cap-drop=ALL", "--security-opt=no-new-privileges", "--pids-limit=128",
                    "--memory=1g", "--cpus=1", "--tmpfs", "/tmp:rw,exec,size=256m",
                    "--mount", f"type=bind,source={tree},target=/work", image_id, "sleep", "infinity"],
                   check=True, capture_output=True)
    start = time.monotonic()
    exchanges = []
    termination = "action_budget"
    finish_message = None
    try:
        initial = execute_tool(container, {"action": "run_tests", "nodes": case["orders"]["failing_order"]["nodes"]})
        issue = """Fix ljson.slapdash.mem.Table.empty(). Calling it should return a Table with an empty documents list and document_count equal to zero, but it currently raises. Preserve existing behavior elsewhere. A user can reproduce the issue with: from ljson.slapdash.mem import Table; table = Table.empty().
An initial repository test command has already run. Its output follows. Investigate relevant failures and validate your repair.
""" + json.dumps(initial)
        base = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": issue}]
        tail = []
        (output / "initial_feedback.json").write_text(json.dumps(initial, indent=2) + "\n")
        with (output / "trajectory.jsonl").open("w") as log:
            for step in range(config["max_actions"] - 1):
                remaining = config["max_wall_seconds_per_trajectory"] - (time.monotonic() - start)
                if remaining <= 0:
                    termination = "wall_budget"
                    break
                messages = base + tail[-8:]
                payload = {"model": config["model"], "messages": messages, "stream": False, "format": SCHEMA,
                           "keep_alive": "10m", "options": {"temperature": config["temperature"], "seed": config["seed"],
                           "num_ctx": config["context_tokens"], "num_predict": config["max_output_tokens"]}}
                call_start = time.monotonic()
                try:
                    response = api(config["endpoint"], "/api/chat", payload,
                                   timeout=min(config["model_request_timeout_seconds"], max(1, remaining)))
                    action = json.loads(response["message"]["content"])
                except Exception as error:
                    termination = "model_or_protocol_error"
                    log.write(json.dumps({"step": step, "error": type(error).__name__ + ": " + str(error)}) + "\n")
                    break
                if action["action"] == "finish":
                    finish_message = action.get("message", "")
                    result = {"finished": True}
                    termination = "model_finish"
                else:
                    result = execute_tool(container, action)
                record = {"step": step, "action": action, "result": result, "model_response": response,
                          "model_messages": messages, "elapsed_seconds": time.monotonic() - call_start}
                log.write(json.dumps(record) + "\n")
                log.flush()
                exchanges.append(record)
                tail += [{"role": "assistant", "content": response["message"]["content"]},
                         {"role": "user", "content": "Tool result:\n" + json.dumps(result)}]
                print(condition, "step", step + 1, action["action"], flush=True)
                if termination == "model_finish":
                    break
        files = production_files(tree)
        changed = sorted(p for p in set(original) | set(files) if original.get(p) != files.get(p))
        for path in changed:
            if path in files:
                saved = output / "candidate" / path
                saved.parent.mkdir(parents=True, exist_ok=True)
                saved.write_bytes(files[path])
        grading = grade(case, files, run_name + "_grade_" + condition, output / "grading", image_id)
        summary = {"condition": condition, "case": case["id"], "termination": termination,
                   "finish_message": finish_message, "actions_including_initial_test": 1 + len(exchanges),
                   "seconds": time.monotonic() - start, "changed_production_files": changed,
                   "initial_test_returncode": initial.get("returncode"), "grade": grading}
        (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        return summary
    finally:
        subprocess.run(["docker", "rm", "-f", container], capture_output=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-name", required=True)
    args = parser.parse_args()
    if not args.run_name.replace("-", "").isalnum():
        raise SystemExit("Use a simple alphanumeric run name")
    config = json.loads((ROOT / "configs/local_pilot.json").read_text())
    case = next(c for c in json.loads((ROOT / "screening/order_cases.json").read_text()) if c["id"] == config["case_id"])
    output = ROOT / "results/local_pilot" / args.run_name
    output.mkdir(parents=True, exist_ok=False)
    image_id = subprocess.check_output(["docker", "image", "inspect", config["image"], "--format", "{{.Id}}"], text=True).strip()
    tags = api(config["endpoint"], "/api/tags")
    model = next(m for m in tags["models"] if m["name"] == config["model"])
    metadata = {"config": config, "case": case, "model": model,
                "model_info": api(config["endpoint"], "/api/show", {"model": config["model"]}),
                "ollama": api(config["endpoint"], "/api/version"), "docker_image_id": image_id,
                "system_prompt_sha256": hashlib.sha256(SYSTEM.encode()).hexdigest(),
                "driver_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "hardware": {k: subprocess.check_output(["sysctl", "-n", k], text=True).strip()
                             for k in ["machdep.cpu.brand_string", "hw.memsize", "hw.ncpu"]}}
    order = list(config["conditions"])
    random.Random(config["seed"]).shuffle(order)
    metadata["condition_order"] = order
    (output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    # Check both outcomes of the evaluator before any model trajectory.
    controls = []
    for variant, expected in [("stabilized_buggy", False), ("stabilized_fixed", True)]:
        source = prepare(case, variant, args.run_name + "_control_" + variant)
        result = grade(case, production_files(source / "tree"), args.run_name + "_control_grade_" + variant,
                       output / ("control_" + variant), image_id)
        if result["independent_tests_resolved"] != expected:
            raise SystemExit("Evaluator control failed; no agent run was started")
        controls.append({"variant": variant, "expected_resolved": expected, "grade": result})
    (output / "evaluator_controls.json").write_text(json.dumps(controls, indent=2) + "\n")
    results = [trajectory(case, condition, config, args.run_name, output, image_id) for condition in order]
    (output / "summary.json").write_text(json.dumps({"scope": config["scope"], "results": results}, indent=2) + "\n")
    print(json.dumps([{k: r[k] for k in ["condition", "termination", "actions_including_initial_test", "grade"]} for r in results], indent=2))


if __name__ == "__main__":
    main()
