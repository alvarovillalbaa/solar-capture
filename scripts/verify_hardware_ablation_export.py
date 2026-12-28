"""Replay archived hardware proposals without solver, network or workspace access."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_capped_dispatch_export import OWNER, ROOT, WRAPPER, digest, require

STUDY = OWNER / "successors/pv-slew-hardware-ablation-v1"
RECEIPT = OWNER / "docs/results/2026/11-28/pv-slew-free-dispatch-verification.json"
PARENT = "successors/pv-slew-free-dispatch-v1/results/export-manifest.json"


def files_to_stage(freeze_pin, study_pin, proposal_pin):
    method = json.loads((STUDY / "freeze.json").read_text())
    require(digest(RECEIPT) == method["parent_receipt_sha256"], "pinned above-cap receipt")
    previous = json.loads(RECEIPT.read_text())["files_sha256"]
    require(digest(OWNER / PARENT) == previous[PARENT], "pinned inherited source manifest")
    files = {ROOT / path: sha for path, sha in json.loads((OWNER / PARENT).read_text())["files_sha256_from_research_root"].items()}
    for path, sha in previous.items():
        name = OWNER / path
        require(name not in files or files[name] == sha, f"same prior evidence {path}")
        files[name] = sha
    files[RECEIPT] = method["parent_receipt_sha256"]
    files.update({STUDY / p: h for p, h in method["files_sha256"].items()})
    files[STUDY / "freeze.json"] = freeze_pin
    files[STUDY / "results/study.json"] = study_pin
    files[STUDY / "results/proposals.json.gz"] = proposal_pin
    first = STUDY / "results/first-attempt.json"
    files[first] = digest(first)
    for p in (Path(__file__), Path(__file__).with_name("verify_capped_dispatch_export.py")):
        files[p.resolve()] = digest(p)
    return files


def verify(freeze_pin, study_pin, proposal_pin, runtimes):
    files = files_to_stage(freeze_pin, study_pin, proposal_pin)
    size = sum(path.stat().st_size for path in files)
    require(size <= 24 * 1024**2, "bounded hardlinked input stage")
    with TemporaryDirectory(prefix="en01-pv-hardware-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for path, expected in files.items():
            require(path.resolve() == path and path.is_relative_to(ROOT) and digest(path) == expected, "confined verified source")
            dst = stage / path.relative_to(ROOT)
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(path, dst)
            require(digest(dst) == expected, "same staged source bytes")
        require(not list(stage.rglob(".git")), "Gitless staged files")
        audit = None
        negative = {}
        for action, runtime in runtimes.items():
            cmd = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), str((STUDY / "run_ablation.py").relative_to(ROOT)),
                   action, "--freeze-sha256", freeze_pin, "--study-sha256", study_pin, "--proposal-sha256", proposal_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=180)
            require(got.returncode == 0, got.stderr)
            if action == "audit":
                audit = json.loads(got.stdout)
                require(audit["status"] == "PASS" and audit["study_sha256"] == study_pin, "exact independent audit")
                cmd[-1] = "0" * 64
                negative[action] = "wrong proposal hash rejected"
            else:
                require(got.stdout.strip() == study_pin, "bitwise replay of certified dispatch bounds")
                cmd[-5] = "0" * 64
                negative[action] = "wrong freeze hash rejected"
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=25)
            require(bad.returncode != 0 and "pinned" in bad.stderr, "wrong hash unexpectedly admitted")
    require(not stage.exists() and all(digest(p) == h for p, h in files.items()), "temporary stage removed with source bytes retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "proposal_sha256": proposal_pin,
            "byte_identical_replay": True, "independent_audit": audit, "wrong_pin_controls": negative,
            "files_sha256_from_research_root": {str(p.relative_to(ROOT)): h for p, h in files.items()},
            "source_files": len(files), "logical_source_bytes": size, "payload_bytes_copied": 0,
            "gitless": True, "temporary_export_removed": True, "denial_probes_per_process": 8,
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--proposal-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256, args.proposal_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
