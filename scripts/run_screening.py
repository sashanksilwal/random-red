"""Reconstruct pinned cases, apply orthogonal patches, and run offline containers.

Source retrieval may need network access; execution containers have none. Raw
project sources stay in ignored tmp/; only manifests, patches, and logs are kept.
"""
import argparse
import concurrent.futures
import hashlib
import io
import json
import subprocess
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGE = "random-red-screening:py39"


def prepare(case, variant, run_name):
    repo = ROOT / "tmp/screening/repos" / case["repository_key"]
    if not repo.exists():
        repo.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", case["repository_url"] + ".git", str(repo)], check=True)
    archive = subprocess.check_output(["git", "-C", str(repo), "archive", case["revision"]])
    target = ROOT / "tmp/screening/prepared" / run_name / case["id"] / variant
    target.mkdir(parents=True, exist_ok=True)
    tree = target / "tree"
    if tree.exists():
        raise RuntimeError(f"Prepared directory already exists; use a fresh --run-name: {tree}")
    tree.mkdir()
    with tarfile.open(fileobj=io.BytesIO(archive)) as stream:
        # All input is from the declared Git revision. Reject unsafe archive paths.
        members = stream.getmembers()
        for member in members:
            resolved = (tree / member.name).resolve()
            if not resolved.is_relative_to(tree.resolve()) or member.islnk():
                raise RuntimeError(f"Unsafe archive member: {member.name}")
            if member.issym():
                link = (tree / member.name).parent / member.linkname
                if not link.resolve().is_relative_to(tree.resolve()):
                    raise RuntimeError(f"Archive symlink escapes source tree: {member.name}")
        stream.extractall(tree, members=members, filter="data")
    patches = list(case.get("common_patches", []))
    if variant.startswith("stabilized"):
        patches.append(case["stabilization_patch"])
    if variant.endswith("fixed"):
        patches.append(case["reference_patch"])
    for path in patches:
        subprocess.run(["patch", "--batch", "--forward", "-p1", "-i", str(ROOT / path)], cwd=tree, check=True, capture_output=True)
    if case.get("regression"):
        (tree / "rr_regression_test.py").write_bytes((ROOT / case["regression"]).read_bytes())
    manifest = dict(case, applied_patches=patches, source_archive_sha256=hashlib.sha256(archive).hexdigest(),
                    patch_sha256={p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in patches})
    if case.get("regression"):
        manifest["regression_sha256"] = hashlib.sha256((ROOT / case["regression"]).read_bytes()).hexdigest()
    (target / "case.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return target


def execute(case, variant, source, output, trials, image_id, mode, benchmark):
    output.mkdir(parents=True, exist_ok=True)
    command = ["docker", "run", "--rm", "--network", "none", "--read-only",
               "--cap-drop=ALL", "--security-opt=no-new-privileges", "--pids-limit=128",
               "--memory=1g", "--cpus=1", "--tmpfs", "/tmp:rw,exec,size=256m",
               "--tmpfs", "/work:rw,exec,size=256m",
               "--mount", f"type=bind,source={source},target=/source,readonly",
               "--mount", f"type=bind,source={ROOT / 'screening'},target=/harness,readonly",
               "--mount", f"type=bind,source={output},target=/evidence",
               image_id, "python", "/harness/run_in_container.py", "--case", case["id"],
               "--variant", variant, "--trials", str(trials), "--mode", mode]
    if benchmark:
        command += ["--benchmark"]
    result = subprocess.run(command, capture_output=True, text=True, timeout=max(180, trials * 70))
    (output / "launcher.json").write_text(json.dumps({"command": command, "returncode": result.returncode,
        "stdout": result.stdout, "stderr": result.stderr, "image_id": image_id}, indent=2) + "\n")
    print(result.stdout.strip() or result.stderr[-2000:], flush=True)
    return result.returncode


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", nargs="*")
    parser.add_argument("--trials", type=int, default=30)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--run-name", required=True)
    parser.add_argument("--mode", choices=["targeted", "full-suite", "order"], default="targeted")
    parser.add_argument("--manifest", default="screening/cases.json")
    parser.add_argument("--variants", nargs="*")
    parser.add_argument("--image", default=IMAGE)
    parser.add_argument("--benchmark", action="store_true")
    args = parser.parse_args()
    if args.trials < 1 or args.workers < 1 or not args.run_name.replace("-", "").replace("_", "").isalnum():
        raise SystemExit("Invalid trials, workers, or run-name")
    cases = json.loads((ROOT / args.manifest).read_text())
    selected = [c for c in cases if args.cases is None or c["id"] in args.cases]
    if args.mode == "full-suite":
        selected = [c for c in selected if c.get("regression")]
    if not selected:
        raise SystemExit("No cases selected")
    image_id = subprocess.check_output(["docker", "image", "inspect", args.image, "--format", "{{.Id}}"], text=True).strip()
    run_output = ROOT / "results/screening" / args.run_name
    run_output.mkdir(parents=True, exist_ok=True)
    manifest_path = run_output / "cases.json"
    if manifest_path.exists():
        raise SystemExit("Run name already has a case manifest; choose a fresh run name")
    manifest_path.write_text(json.dumps(selected, indent=2) + "\n")
    jobs = []
    for case in selected:
        variants = ["stabilized_fixed"] if args.mode == "full-suite" else (["natural_buggy", "stabilized_buggy", "natural_fixed", "stabilized_fixed"] if case.get("regression") else ["natural", "stabilized"])
        if args.variants is not None:
            variants = [v for v in variants if v in args.variants]
        for variant in variants:
            output = ROOT / "results/screening" / args.run_name / case["id"] / variant
            if output.exists():
                raise SystemExit(f"Evidence already exists: {output}")
            # Keep each run's prepared sources separate without touching raw Git checkouts.
            source = prepare(case, variant, args.run_name)
            jobs.append((case, variant, source, output, args.trials, image_id, args.mode, args.benchmark))
    if not jobs:
        raise SystemExit("No case variants selected")
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        codes = list(pool.map(lambda job: execute(*job), jobs))
    if any(codes):
        raise SystemExit("Some container jobs failed; inspect launcher.json")


if __name__ == "__main__":
    main()
