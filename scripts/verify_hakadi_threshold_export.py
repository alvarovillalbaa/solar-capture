"""Verify the frozen solar feasibility targets with their exact consumer inputs."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_capped_dispatch_export import OWNER, ROOT, WRAPPER, digest, require

STUDY = OWNER/"successors/pv-slew-hakadi-threshold-v1"
PARENT = OWNER/"docs/results/2026/12-02/pv-slew-stock-reoptimization-verification.json"
SCREEN = ROOT/"energy-orchestration/successors/solar-hakadi-string-count-v1/results/study.json"
RECEIPT = ROOT/"energy-orchestration/docs/results/2026/12-02/solar-hakadi-string-count-verification.json"
REFINED = OWNER/"successors/pv-slew-hakadi-threshold-v1.1"
THRESHOLD_RECEIPT = OWNER/"docs/results/2026/12-02/pv-slew-hakadi-threshold-first-verification.json"


def verify(freeze_pin, study_pin, proposal_pin, runtimes, refined):
    directory, parent = (REFINED, THRESHOLD_RECEIPT) if refined else (STUDY, PARENT)
    freeze = directory/"freeze.json"
    require(digest(freeze) == freeze_pin, "pinned stock target method")
    method = json.loads(freeze.read_bytes())
    pin = method["parent_receipt_sha256"]
    require(digest(parent) == pin, "pinned parent verification")
    files = {ROOT/n: h for n, h in json.loads(parent.read_bytes())["files_sha256_from_research_root"].items()}
    files.update({directory/n: h for n, h in method["files_sha256"].items()})
    tool, first = Path(__file__).resolve(), directory/"results/first-attempt.json"
    archive = directory/"results/proposals.json.gz"
    require(digest(archive) == proposal_pin, "pinned trial records")
    if not refined:
        files.update({RECEIPT: method["string_count_receipt_sha256"], SCREEN: method["screen_sha256"]})
    files.update({parent: pin, freeze: freeze_pin, directory/"results/study.json": study_pin,
                  archive: proposal_pin, first: digest(first), tool: digest(tool)})
    for i, record in enumerate(json.loads(gzip.decompress(archive.read_bytes())), 1):
        trial = directory/f"results/trial-{i}.json.gz"
        require(json.loads(gzip.decompress(trial.read_bytes())) == record, "individual trial archive matches")
        files[trial] = digest(trial)
    roots = {"solar-capture", "energy-orchestration"}
    for path, h in files.items():
        require(path.resolve() == path and path.is_relative_to(ROOT) and path.relative_to(ROOT).parts[0] in roots
                and ".git" not in path.relative_to(ROOT).parts and digest(path) == h, "confined verified input")
    size = sum(path.stat().st_size for path in files)
    require(size <= 24*1024**2, "bounded hardlinked input stage")
    with TemporaryDirectory(prefix="en01-hakadi-threshold-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, h in files.items():
            path = stage/src.relative_to(ROOT)
            path.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, path)
            require(digest(path) == h, "pinned staged payload")
        require({p.name for p in stage.iterdir()} == roots and not any(stage.rglob(".git")), "both Gitless source owners")
        filename = "run_refined.py" if refined else "run_threshold.py"
        entry = str((directory/filename).relative_to(ROOT))

        def verify_action(action):
            cmd = [runtimes[action], "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), entry, action,
                   "--freeze-sha256", freeze_pin, "--proposal-sha256", proposal_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=600)
            require(got.returncode == 0, got.stderr)
            if action == "audit":
                result = json.loads(got.stdout)
                require(result["status"] == "PASS" and result["study_sha256"] == study_pin, "independent threshold stock audit")
                index = -3
            else:
                require(got.stdout.strip() == study_pin, "byte-identical threshold replay")
                result = None
                index = -1
            cmd[index] = "0"*64
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            require(bad.returncode != 0 and "pinned" in bad.stderr, "incorrect input pin refused")
            return result

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, audit = pool.map(verify_action, ("replay", "audit"))
    require(replay is None and audit is not None and not stage.exists()
            and all(digest(path) == h for path, h in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "proposal_sha256": proposal_pin,
            "byte_identical_replay": True, "independent_audit": audit, "source_files": len(files), "logical_bytes": size,
            "wrong_pin_controls": {"replay": "study", "audit": "proposal"}, "denial_probes_per_process": 8,
            "payload_bytes_copied": 0, "gitless": True, "temporary_export_removed": True,
            "files_sha256_from_research_root": {str(p.relative_to(ROOT)): h for p, h in files.items()},
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--proposal-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    cli.add_argument("--refined", action="store_true")
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256, args.proposal_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}, args.refined), sort_keys=True, indent=2))
