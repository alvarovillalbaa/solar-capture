"""Replay and independently audit the grid-stock solar dispatch."""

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

OWNERS = {"solar-capture", "energy-orchestration"}


def verify(freeze_pin, study_pin, proposal_pin, runtimes, repair):
    study = OWNER / "successors" / ("pv-slew-grid-stock-v1.1" if repair else "pv-slew-grid-stock-v1")
    freeze = study / "freeze.json"
    result = study / "results/study.json"
    archive = study / "results/proposals.json.gz"
    require(digest(freeze) == freeze_pin and digest(result) == study_pin and digest(archive) == proposal_pin,
            "pinned solar grid dispatch inputs")
    method = json.loads(freeze.read_bytes())
    files = {ROOT / n: h for n, h in method["source_sha256"].items()}
    files.update({study / n: h for n, h in method["files_sha256"].items()})
    tool, first = Path(__file__).resolve(), study / "results/first-attempt.json"
    files.update({freeze: freeze_pin, result: study_pin, archive: proposal_pin, first: digest(first), tool: digest(tool)})
    for i, record in enumerate(json.loads(gzip.decompress(archive.read_bytes())), 1):
        trial = study / f"results/trial-{i}.json.gz"
        require(json.loads(gzip.decompress(trial.read_bytes())) == record, "first trial records retained exactly")
        files[trial] = digest(trial)
    size = sum(path.stat().st_size for path in files)
    require(size < 24*1024**2, "bounded input stage")
    with TemporaryDirectory(prefix="en01-grid-stock-dispatch-", dir="/private/tmp") as name:
        stage = Path(name)
        for src, expected in files.items():
            relative = src.relative_to(ROOT)
            require(src.resolve() == src and relative.parts[0] in OWNERS and ".git" not in relative.parts
                    and digest(src) == expected, "confined pinned dispatch artifact")
            require(relative.parts[0] == "solar-capture" or src.suffix == ".json", "other owner JSON artifacts only")
            path = stage / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, path)
            require(digest(path) == expected, "identical staged artifact")
        require({p.name for p in stage.iterdir()} == OWNERS and not any(stage.rglob(".git")), "two Gitless source owners")
        filename = "run_blend_repair.py" if repair else "run_grid_dispatch.py"
        entry = str((study / filename).relative_to(ROOT))

        def verify_action(action):
            cmd = [runtimes[action], "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), entry, action,
                   "--freeze-sha256", freeze_pin, "--proposal-sha256", proposal_pin, "--study-sha256", study_pin]
            run = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=600)
            require(run.returncode == 0, run.stderr)
            if action == "audit":
                proof = json.loads(run.stdout)
                require(proof["status"] == "PASS" and proof["study_sha256"] == study_pin
                        and proof["proposal_sha256"] == proposal_pin and proof["runs_checked"] == 100,
                        "independent audit of the full retained dispatch cohort")
                cmd[-3] = "0" * 64
            else:
                require(run.stdout.strip() == study_pin, "byte-identical exact dispatch replay")
                proof = None
                cmd[-1] = "0" * 64
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            require(bad.returncode != 0 and "pinned" in bad.stderr, "incorrect dispatch pin refused")
            print(f"Gitless grid-stock solar dispatch {action} passed", file=sys.stderr, flush=True)
            return proof

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, audit = pool.map(verify_action, ("replay", "audit"))
    require(replay is None and audit is not None and not stage.exists()
            and all(digest(src) == h for src, h in files.items()), "stage removed and inputs retained")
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
    cli.add_argument("--repair", action="store_true")
    args = cli.parse_args()
    receipt = verify(args.freeze_sha256, args.study_sha256, args.proposal_sha256,
                     {"replay": args.replay_python, "audit": args.audit_python}, args.repair)
    print(json.dumps(receipt, sort_keys=True, indent=2))
