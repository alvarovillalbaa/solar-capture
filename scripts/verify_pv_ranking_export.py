"""Verify the PV ranking thresholds in a read-only Gitless tree."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_capped_dispatch_export import OWNER, ROOT, WRAPPER, digest, require

STUDY = OWNER / "successors/pv-lab-ranking-uncertainty-v1"
PARENT = OWNER / "docs/results/2026/12-02/pv-sparse-lab-transfer-verification.json"


def manifest(freeze_pin, study_pin):
    freeze = STUDY / "freeze.json"
    require(digest(freeze) == freeze_pin, "pinned PV ranking freeze")
    method = json.loads(freeze.read_bytes())
    parent_pin = method["parent_receipt_sha256"]
    require(digest(PARENT) == parent_pin, "pinned sparse-matrix verification")
    paths = {OWNER / name: pin for name, pin in json.loads(PARENT.read_bytes())["files_sha256"].items()}
    first = STUDY / "results/first-attempt.json"
    paths.update({PARENT: parent_pin, freeze: freeze_pin, STUDY / "results/study.json": study_pin, first: digest(first)})
    paths.update({STUDY / n: h for n, h in method["files_sha256"].items()})
    for path in (Path(__file__).resolve(), Path(__file__).resolve().with_name("verify_capped_dispatch_export.py")):
        paths[path] = digest(path)
    for path, expected in paths.items():
        require(path.resolve() == path and path.is_relative_to(OWNER) and ".git" not in path.relative_to(OWNER).parts
                and digest(path) == expected, "confined pinned input")
    return paths


def check(stage, action, runtime, freeze_pin, study_pin):
    entry = (STUDY / "run_ranking.py").relative_to(ROOT)
    command = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), str(entry), action,
               "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
    output = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=180)
    require(output.returncode == 0, output.stderr)
    if action == "audit":
        proof = json.loads(output.stdout)
        require(proof["status"] == "PASS" and proof["study_sha256"] == study_pin, "pinned independent audit")
        command[-1] = "0" * 64
        control = "wrong study pin rejected"
    else:
        require(output.stdout.strip() == study_pin, "byte-identical ranking outcomes")
        proof = None
        command[-3] = "0" * 64
        control = "wrong freeze pin rejected"
    rejected = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=20)
    require(rejected.returncode != 0 and "pinned" in rejected.stderr, "incorrect pin refused")
    print(f"Gitless PV ranking {action} passed", file=sys.stderr, flush=True)
    return proof, control


def verify(freeze_pin, study_pin, runtimes):
    paths = manifest(freeze_pin, study_pin)
    size = sum(path.stat().st_size for path in paths)
    require(size <= 4*1024**2, "bounded input stage")
    with TemporaryDirectory(prefix="en01-pv-ranking-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, expected in paths.items():
            dst = stage / src.relative_to(ROOT)
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            require(digest(dst) == expected, "same staged input bytes")
        require(not any(stage.rglob(".git")), "Gitless stage")
        with ThreadPoolExecutor(max_workers=2) as pool:
            tasks = {action: pool.submit(check, stage, action, runtime, freeze_pin, study_pin)
                     for action, runtime in runtimes.items()}
            outcomes = {action: task.result() for action, task in tasks.items()}
    require(not stage.exists() and all(digest(src) == h for src, h in paths.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "exact_replay": True,
            "independent_audit": outcomes["audit"][0], "correct_pin_controls": {"replay": "PASS", "audit": "PASS"},
            "wrong_pin_controls": {action: outcome[1] for action, outcome in outcomes.items()},
            "source_files": len(paths), "logical_bytes": size, "payload_bytes_copied": 0,
            "gitless": True, "temporary_export_removed": True, "denial_probes_per_process": 8,
            "files_sha256": {str(src.relative_to(OWNER)): h for src, h in paths.items()},
            "runtimes": {action: subprocess.check_output([p, "--version"], text=True).strip()
                         for action, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
