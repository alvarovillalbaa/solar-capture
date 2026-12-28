"""Verify matched-span PV energy in a network-denied Gitless stage."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_capped_dispatch_export import OWNER, ROOT, WRAPPER, digest, require

STUDY = OWNER / "successors/pv-lab-daily-energy-v1"


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY / "freeze.json"
    require(digest(freeze) == freeze_pin, "pinned PV energy method")
    method = json.loads(freeze.read_bytes())
    first = STUDY / "results/first-attempt.json"
    verifier = Path(__file__).resolve()
    wrapper = verifier.with_name("verify_capped_dispatch_export.py")
    paths = {OWNER / name: value for name, value in method["source_sha256"].items()}
    paths.update({STUDY / name: value for name, value in method["files_sha256"].items()})
    paths.update({freeze: freeze_pin, first: digest(first), STUDY / "results/study.json": study_pin,
                  verifier: digest(verifier), wrapper: digest(wrapper)})
    size = sum(path.stat().st_size for path in paths)
    require(size < 8 * 1024**2, "bounded hardlinked input stage")
    with TemporaryDirectory(prefix="en01-pv-energy-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, expected in paths.items():
            path = src.relative_to(ROOT)
            require(src.resolve() == src and src.is_relative_to(OWNER) and ".git" not in path.parts
                    and digest(src) == expected, "confined verified inputs")
            dst = stage / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            require(digest(dst) == expected, "identical source bytes")
        require(not any(stage.rglob(".git")), "Gitless source stage")
        entry = str((STUDY / "run_energy.py").relative_to(ROOT))

        def verify_action(action):
            command = [runtimes[action], "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), entry, action,
                       "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            good = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=300)
            require(good.returncode == 0, good.stderr)
            command[-3 if action == "replay" else -1] = "0" * 64
            bad = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=20)
            require(bad.returncode != 0 and "pinned PV energy" in bad.stderr, "incorrect pin rejected")
            return good.stdout.strip()

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, independent = pool.map(verify_action, ("replay", "audit"))
    audit = json.loads(independent)
    require(replay == study_pin and audit["status"] == "PASS" and audit["study_sha256"] == study_pin,
            "byte-identical replay and independent exact audit")
    require(not stage.exists() and all(digest(src) == value for src, value in paths.items()),
            "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "exact_replay": True,
            "independent_audit": audit, "gitless": True, "wrong_pin_controls": {"replay": "freeze", "audit": "study"},
            "denial_probes_per_process": 8, "source_files": len(paths), "logical_bytes": size,
            "payload_bytes_copied": 0, "temporary_export_removed": True,
            "files_sha256": {str(src.relative_to(OWNER)): value for src, value in paths.items()},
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
