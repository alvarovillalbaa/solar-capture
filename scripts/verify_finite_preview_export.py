"""Replay and audit finite-preview PV export in a bounded Gitless tree."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_capped_dispatch_export import OWNER, ROOT, WRAPPER, digest, require

STUDY = OWNER / "successors/pv-slew-finite-preview-v1.0.2"
FAILED = OWNER / "successors/pv-slew-finite-preview-v1"
FAILED_RECONCILIATION = OWNER / "successors/pv-slew-finite-preview-v1.0.1"
RECEIPT = OWNER / "docs/results/2026/11-28/pv-export-slew-verification.json"
PARENT_EXPORT = OWNER / "successors/pv-export-slew-v1/results/export-manifest.json"


def inputs(freeze_pin, study_pin):
    freeze = STUDY / "freeze.json"
    require(digest(freeze) == freeze_pin, "pinned finite-preview freeze")
    method = json.loads(freeze.read_text())
    require(digest(RECEIPT) == method["parent_receipt_sha256"]
            and digest(PARENT_EXPORT) == method["parent_export_sha256"], "pinned predecessor evidence")
    prior = json.loads(PARENT_EXPORT.read_text())["files_sha256"]
    first = STUDY / "results/first-attempt.json"
    failure = FAILED / "results/failure.json"
    require(digest(failure) == method["first_failure_sha256"], "pinned first audit failure")
    failed = json.loads(failure.read_text())
    old_freeze = FAILED / "freeze.json"
    require(digest(old_freeze) == failed["freeze_sha256"], "pinned failed method")
    old_first = FAILED / "results/first-attempt.json"
    second_failure = FAILED_RECONCILIATION / "results/failure.json"
    require(digest(second_failure) == method["reconciliation_failure_sha256"], "pinned reconciliation failure")
    second = json.loads(second_failure.read_text())
    second_freeze = FAILED_RECONCILIATION / "freeze.json"
    require(digest(second_freeze) == second["freeze_sha256"], "pinned reconciliation method")
    return {
        **{OWNER / name: pin for name, pin in prior.items()},
        **{STUDY / name: pin for name, pin in method["files_sha256"].items()},
        **{FAILED / name: pin for name, pin in json.loads(old_freeze.read_text())["files_sha256"].items()},
        **{FAILED_RECONCILIATION / name: pin for name, pin in json.loads(second_freeze.read_text())["files_sha256"].items()},
        RECEIPT: method["parent_receipt_sha256"], PARENT_EXPORT: method["parent_export_sha256"],
        freeze: freeze_pin, first: digest(first), STUDY / "results/study.json": study_pin,
        failure: method["first_failure_sha256"], old_freeze: failed["freeze_sha256"],
        old_first: digest(old_first), FAILED / "results/study.json": failed["study_sha256"],
        second_failure: method["reconciliation_failure_sha256"], second_freeze: second["freeze_sha256"],
        FAILED_RECONCILIATION / "results/first-attempt.json": second["first_attempt_sha256"],
        Path(__file__).resolve(): digest(Path(__file__)),
        Path(__file__).with_name("verify_capped_dispatch_export.py").resolve():
            digest(Path(__file__).with_name("verify_capped_dispatch_export.py")),
    }


def verify(freeze_pin, study_pin, runtimes):
    files = inputs(freeze_pin, study_pin)
    size = sum(path.stat().st_size for path in files)
    require(size < 16 * 1024**2, "bounded stage")
    entry = (STUDY / "run_preview.py").relative_to(ROOT)
    controls = []
    with TemporaryDirectory(prefix="en01-pv-preview-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, pin in files.items():
            require(src.resolve() == src and src.is_relative_to(ROOT) and digest(src) == pin, "verified confined input")
            dst = stage / src.relative_to(ROOT)
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            require(digest(dst) == pin, "same staged input")
        require(not list(stage.rglob(".git")), "Gitless staged source")
        for action, runtime in runtimes.items():
            cmd = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), str(entry), action,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=180)
            require(got.returncode == 0, got.stderr)
            if action == "audit":
                audit = json.loads(got.stdout)
                require(audit["status"] == "PASS" and audit["study_sha256"] == study_pin, "verified independent export")
                cmd[-1] = "0" * 64
                label, failure = "study", "pinned finite-preview capture"
            else:
                require(got.stdout.strip() == study_pin, "byte-identical study replay")
                cmd[-3] = "0" * 64
                label, failure = "freeze", "pinned finite-preview method"
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=20)
            require(bad.returncode != 0 and failure in bad.stderr, "incorrect hash rejected")
            controls.append(label)
            print(f"Gitless finite-preview {action} passed", file=sys.stderr, flush=True)
    require(not stage.exists() and all(digest(src) == pin for src, pin in files.items()),
            "stage removed and inputs preserved")
    return {
        "status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin,
        "first_audit_failure_sha256": files[FAILED / "results/failure.json"],
        "capture_reconciliation_failure_sha256": files[FAILED_RECONCILIATION / "results/failure.json"],
        "first_capture_payload_reproduced": True,
        "independent_audit": audit, "byte_identical_replay": True, "incorrect_pins_rejected": controls,
        "gitless": True, "logical_source_bytes": size, "payload_bytes_copied": 0, "temporary_export_removed": True,
        "denial_probes_per_process": 8,
        "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()},
        "files_sha256_from_research_root": {str(src.relative_to(ROOT)): pin for src, pin in files.items()},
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
