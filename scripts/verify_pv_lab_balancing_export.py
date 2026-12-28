"""Verify continuous PV storage correction in a network-denied Gitless export."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_capped_dispatch_export import OWNER, ROOT, WRAPPER, digest, require

STUDY = OWNER / "successors/pv-lab-balancing-v1"


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY / "freeze.json"
    study = STUDY / "results/study.json"
    first = study.with_name("first-attempt.json")
    require(digest(freeze) == freeze_pin and digest(study) == study_pin, "pinned PV balance inputs")
    method = json.loads(freeze.read_bytes())
    here = Path(__file__).resolve()
    wrapper = here.with_name("verify_capped_dispatch_export.py")
    paths = {OWNER / name: pin for name, pin in method["source_sha256"].items()}
    paths.update({STUDY / name: pin for name, pin in method["files_sha256"].items()})
    paths.update({freeze: freeze_pin, first: digest(first), study: study_pin, here: digest(here), wrapper: digest(wrapper)})
    logical = sum(p.stat().st_size for p in paths)
    require(logical < 12 * 1024**2, "bounded hardlinked input stage")
    entry = str((STUDY / "run_balance.py").relative_to(ROOT))
    with TemporaryDirectory(prefix="en01-pv-balance-verify-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, expected in paths.items():
            path = src.relative_to(ROOT)
            require(src.resolve() == src and src.is_relative_to(OWNER) and ".git" not in path.parts
                    and digest(src) == expected, "confined verified inputs")
            dst = stage / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            require(digest(dst) == expected, "identical staged bytes")
        require(not any(stage.rglob(".git")), "Gitless source stage")

        def invoke(action, requested_freeze=freeze_pin, requested_study=study_pin):
            cmd = [runtimes[action], "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), entry, action,
                   "--freeze-sha256", requested_freeze, "--study-sha256", requested_study]
            return subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=60)

        def verify_action(action):
            good = invoke(action)
            require(good.returncode == 0, good.stderr)
            wrong = "0" * 64
            bad = invoke(action, requested_freeze=wrong) if action == "replay" else invoke(action, requested_study=wrong)
            require(bad.returncode != 0 and "pinned PV balance" in bad.stderr, "incorrect pin rejected")
            return good.stdout.strip()

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, independent = pool.map(verify_action, ("replay", "audit"))
        dst = stage / study.relative_to(ROOT)
        bad_study = json.loads(dst.read_bytes())
        m = next(iter(bad_study["results"]["point_power"].values()))
        m["raw_ideal"][0]["maximum_stock_change"]["seconds_from_start"] = "-1"
        dst.unlink()
        dst.write_text(json.dumps(bad_study), encoding="utf-8")
        bad = invoke("audit", requested_study=digest(dst))
        require(bad.returncode != 0 and "exact block endpoints, interior stock extrema" in bad.stderr,
                "audit refused a rehashed invalid witness time")

    audit = json.loads(independent)
    require(replay == study_pin and audit["status"] == "PASS" and audit["study_sha256"] == study_pin,
            "byte-identical replay and independent exact audit")
    require(not stage.exists() and all(digest(src) == pin for src, pin in paths.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "exact_replay": True,
            "independent_audit": audit, "gitless": True, "wrong_pin_controls": {"replay": "freeze", "audit": "study"},
            "rehashed_invalid_witness_time_rejected": True, "denial_probes_per_process": 8,
            "source_files": len(paths), "logical_bytes": logical, "payload_bytes_copied": 0,
            "temporary_export_removed": True, "files_sha256": {str(src.relative_to(OWNER)): pin for src, pin in paths.items()},
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    report = verify(args.freeze_sha256, args.study_sha256, {"replay": args.replay_python, "audit": args.audit_python})
    print(json.dumps(report, sort_keys=True, indent=2))
