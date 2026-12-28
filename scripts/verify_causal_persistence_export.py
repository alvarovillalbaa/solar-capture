"""Verify the frozen PV persistence study in an isolated Gitless source tree."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_capped_dispatch_export import OWNER, ROOT, WRAPPER, digest, require

STUDY = OWNER / "successors/pv-slew-causal-persistence-v1"
RECEIPT = OWNER / "docs/results/2026/12-02/pv-slew-finite-preview-verification.json"


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY / "freeze.json"
    require(digest(freeze) == freeze_pin, "pinned causal-persistence method")
    method = json.loads(freeze.read_bytes())
    receipt_pin = method["parent_receipt_sha256"]
    require(digest(RECEIPT) == receipt_pin, "pinned finite-preview receipt")
    prior = json.loads(RECEIPT.read_bytes())["files_sha256_from_research_root"]
    first = STUDY / "results/first-attempt.json"
    wrapper = Path(__file__).resolve()
    files = {**{ROOT / name: pin for name, pin in prior.items()},
             **{STUDY / name: pin for name, pin in method["files_sha256"].items()},
             RECEIPT: receipt_pin, freeze: freeze_pin, first: digest(first),
             STUDY / "results/study.json": study_pin, wrapper: digest(wrapper)}
    size = sum(path.stat().st_size for path in files)
    require(size < 16 * 1024**2, "bounded Gitless study")
    entry = (STUDY / "run_persistence.py").relative_to(ROOT)
    with TemporaryDirectory(prefix="en01-pv-persistence-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, pin in files.items():
            require(src.resolve() == src and src.is_relative_to(ROOT) and digest(src) == pin, "verified confined input")
            dst = stage / src.relative_to(ROOT)
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            require(digest(dst) == pin, "same staged input")
        require(not list(stage.rglob(".git")), "Gitless tree")
        for action, runtime in runtimes.items():
            cmd = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), str(entry), action,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=180)
            require(got.returncode == 0, got.stderr)
            if action == "audit":
                audit = json.loads(got.stdout)
                require(audit["status"] == "PASS" and audit["study_sha256"] == study_pin, "independent causal audit")
                cmd[-1] = "0" * 64
                fault = "pinned causal-persistence capture"
            else:
                require(got.stdout.strip() == study_pin, "byte-identical causal-persistence replay")
                cmd[-3] = "0" * 64
                fault = "pinned causal-persistence method"
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=20)
            require(bad.returncode != 0 and fault in bad.stderr, "incorrect hash rejected")
            print(f"Gitless causal-persistence {action} passed", file=sys.stderr, flush=True)
    require(not stage.exists() and all(digest(src) == pin for src, pin in files.items()),
            "stage removed and inputs preserved")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin,
            "independent_audit": audit, "byte_identical_replay": True, "incorrect_pins_rejected": ["freeze", "study"],
            "gitless": True, "logical_source_bytes": size, "payload_bytes_copied": 0, "temporary_export_removed": True,
            "denial_probes_per_process": 8,
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()},
            "files_sha256_from_research_root": {str(src.relative_to(ROOT)): pin for src, pin in files.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
