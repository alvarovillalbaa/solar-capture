"""Reproduce the two-month sparse-matrix test in a read-only Gitless tree."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_capped_dispatch_export import OWNER, ROOT, WRAPPER, digest, require

STUDY = OWNER / "successors/pv-sparse-lab-transfer-v1"


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY / "freeze.json"
    require(digest(freeze) == freeze_pin, "pinned sparse-matrix freeze")
    method = json.loads(freeze.read_bytes())
    paths = {OWNER / name: pin for name, pin in method["bound_owner_files_sha256"].items()}
    paths.update({STUDY / n: h for n, h in method["files_sha256"].items()})
    first = STUDY / "results/first-attempt.json"
    paths.update({freeze: freeze_pin, STUDY / "results/study.json": study_pin, first: digest(first)})
    size = sum(path.stat().st_size for path in paths)
    require(size <= 4 * 1024**2, "bounded measured laboratory input stage")
    with TemporaryDirectory(prefix="en01-sparse-lab-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for path, pin in paths.items():
            require(path.resolve() == path and path.is_relative_to(OWNER) and ".git" not in path.relative_to(OWNER).parts
                    and digest(path) == pin, "confined verified payload")
            target = stage / path.relative_to(ROOT)
            target.parent.mkdir(parents=True, exist_ok=True)
            os.link(path, target)
            require(digest(target) == pin, "same staged input")
        require(not any(stage.rglob(".git")), "Gitless source stage")
        entry = str((STUDY / "run_tri.py").relative_to(ROOT))

        def verify_action(action):
            cmd = [runtimes[action], "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), entry, action,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=90)
            require(got.returncode == 0, got.stderr)
            report = None
            if action == "audit":
                report = json.loads(got.stdout)
                require(report["status"] == "PASS" and report["study_sha256"] == study_pin, "same independent audit")
                index = -1
            else:
                require(got.stdout.strip() == study_pin, "byte-identical laboratory transfer")
                index = -3
            cmd[index] = "0" * 64
            rejected = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=20)
            require(rejected.returncode != 0 and "pinned" in rejected.stderr, "incorrect freeze or outcome pin rejected")
            return report

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, audit = pool.map(verify_action, ("replay", "audit"))
    require(replay is None and audit is not None and not stage.exists()
            and all(digest(path) == pin for path, pin in paths.items()), "stage removed and inputs retained")
    return {
        "status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "exact_replay": True,
        "independent_audit": audit, "wrong_pin_controls": {"replay": "freeze", "audit": "study"},
        "source_files": len(paths), "logical_bytes": size, "payload_bytes_copied": 0, "gitless": True,
        "temporary_export_removed": True, "denial_probes_per_process": 8,
        "files_sha256": {str(p.relative_to(OWNER)): h for p, h in paths.items()},
        "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()},
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
