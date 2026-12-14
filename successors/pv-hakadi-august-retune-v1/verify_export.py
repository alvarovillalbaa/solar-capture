"""Replay both exact retunes and audit stock from a Gitless source stage."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from run_august_retune import FREEZE, HERE, OUT, OWNER, ROOT, bind, digest, load, need

sys.path.insert(0, str(OWNER / "scripts"))
from verify_capped_dispatch_export import WRAPPER


def verify(freeze_pin, study_pin, runtimes):
    *_, method = bind()
    need(load(FREEZE) == method and digest(FREEZE) == freeze_pin, "pinned retune method")
    files = method["source_sha256"] | {str((HERE / n).relative_to(ROOT)): h for n, h in method["files_sha256"].items()}
    first = OUT / "first-attempt.json"
    files.update({str(p.relative_to(ROOT)): h for p, h in ((FREEZE, freeze_pin), (OUT / "study.json", study_pin),
                                                         (first, digest(first)))})
    owners = {"solar-capture", "energy-orchestration", "storage-density"}
    size = 0
    for name, pin in files.items():
        src = ROOT / name
        path = src.relative_to(ROOT)
        need(src.resolve() == src and ".git" not in path.parts and path.parts[0] in owners
             and (path.parts[0] == "solar-capture" or src.suffix == ".json") and digest(src) == pin, "confined pinned source")
        size += src.stat().st_size
    need(size < 24 * 1024**2, "bounded input stage")
    with TemporaryDirectory(prefix="en01-august-retune-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for name, pin in files.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            os.link(ROOT / name, path)
            need(digest(path) == pin, "identical staged sources")
        need({p.name for p in stage.iterdir()} == owners and not any(stage.rglob(".git")), "isolated Gitless owners")

        def verify_action(action):
            entry = str((HERE / "run_august_retune.py").relative_to(ROOT))
            command = [runtimes[action], "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), entry, action,
                       "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            output = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=180)
            need(output.returncode == 0, output.stderr)
            command[-1] = "0" * 64
            bad = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=30)
            need(bad.returncode != 0 and "pinned August retune result" in bad.stderr, "incorrect study hash refused")
            return output.stdout.strip()

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, report = pool.map(verify_action, ("replay", "audit"))
    audit = json.loads(report)
    need(replay == study_pin and audit["status"] == "PASS" and audit["study_sha256"] == study_pin, "exact replay and independent audit")
    need(not stage.exists() and all(digest(ROOT / path) == h for path, h in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "exact_replay": True,
            "independent_audit": audit, "gitless": True, "denial_probes_per_process": 8, "payload_bytes_copied": 0,
            "wrong_study_hash_rejected_by": list(runtimes), "source_files": len(files), "logical_bytes": size,
            "temporary_export_removed": True, "files_sha256_from_research_root": files,
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
