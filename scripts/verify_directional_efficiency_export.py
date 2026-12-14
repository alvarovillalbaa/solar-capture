"""Verify exact directional efficiencies in a bounded Gitless source tree."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_hardware_ablation_export import OWNER, ROOT, WRAPPER, digest, require

STUDY = OWNER / "successors/pv-slew-directional-efficiency-v1.0.1"
FAILED = OWNER / "successors/pv-slew-directional-efficiency-v1"
RECEIPT = OWNER / "docs/results/2026/12-02/pv-slew-hardware-ablation-verification.json"


def files_to_stage(freeze_pin, study_pin, proposal_pin):
    freeze = STUDY / "freeze.json"
    require(digest(freeze) == freeze_pin, "pinned directional freeze")
    method = json.loads(freeze.read_text())
    require(digest(RECEIPT) == method["hardware_receipt_sha256"], "pinned hardware receipt")
    paths = {ROOT / p: h for p, h in json.loads(RECEIPT.read_text())["files_sha256_from_research_root"].items()}
    first = STUDY / "results/first-attempt.json"
    paths.update({RECEIPT: method["hardware_receipt_sha256"], freeze: freeze_pin,
                  STUDY / "results/study.json": study_pin, first: digest(first),
                  STUDY / "results/proposals.json.gz": proposal_pin})
    paths.update({STUDY / n: h for n, h in method["files_sha256"].items()})
    failure = FAILED / "results/failure.json"
    require(digest(failure) == method["first_failure_sha256"], "pinned first failure")
    failed = json.loads(failure.read_text())
    failed_freeze = FAILED / "freeze.json"
    require(digest(failed_freeze) == failed["freeze_sha256"], "pinned failed method")
    paths.update({failure: method["first_failure_sha256"], failed_freeze: failed["freeze_sha256"],
                  FAILED / "results/first-attempt.json": failed["first_attempt_sha256"]})
    paths.update({FAILED / n: h for n, h in json.loads(failed_freeze.read_text())["files_sha256"].items()})
    tool = Path(__file__).resolve()
    paths[tool] = digest(tool)
    return paths


def verify(freeze_pin, study_pin, proposal_pin, runtimes):
    paths = files_to_stage(freeze_pin, study_pin, proposal_pin)
    size = sum(p.stat().st_size for p in paths)
    require(size <= 24 * 1024**2, "bounded hardlinked input stage")
    with TemporaryDirectory(prefix="en01-pv-directional-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, pin in paths.items():
            require(src.resolve() == src and src.is_relative_to(ROOT) and digest(src) == pin, "verified confined input")
            dst = stage / src.relative_to(ROOT)
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            require(digest(dst) == pin, "same staged source bytes")
        require(not list(stage.rglob(".git")), "Gitless staged files")
        audit, negatives = None, {}
        entry = str((STUDY / "run_directional.py").relative_to(ROOT))
        for action, runtime in runtimes.items():
            cmd = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), entry, action,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin, "--proposal-sha256", proposal_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=300)
            require(got.returncode == 0, got.stderr)
            if action == "audit":
                audit = json.loads(got.stdout)
                require(audit["status"] == "PASS" and audit["study_sha256"] == study_pin, "same independent audit")
                cmd[-1] = "0" * 64
                negatives[action] = "wrong proposal pin rejected"
            else:
                require(got.stdout.strip() == study_pin, "byte-identical directional replay")
                cmd[-5] = "0" * 64
                negatives[action] = "wrong freeze pin rejected"
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            require(bad.returncode != 0 and "pinned" in bad.stderr, "wrong hash unexpectedly admitted")
            print(f"Gitless directional efficiency {action} passed", file=sys.stderr, flush=True)
    require(not Path(tmp).exists() and all(digest(src) == h for src, h in paths.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "proposal_sha256": proposal_pin,
            "independent_audit": audit, "byte_identical_replay": True, "wrong_pin_controls": negatives,
            "source_files": len(paths), "logical_source_bytes": size, "payload_bytes_copied": 0, "gitless": True,
            "temporary_export_removed": True, "denial_probes_per_process": 8,
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()},
            "files_sha256_from_research_root": {str(src.relative_to(ROOT)): h for src, h in paths.items()}}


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
