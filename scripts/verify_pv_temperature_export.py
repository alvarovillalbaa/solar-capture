"""Replay the PV temperature study offline in a Gitless source export."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_capped_dispatch_export import OWNER, ROOT, WRAPPER, digest, require

STUDY = OWNER / "successors/pv-lab-temperature-drift-v1"


def verify(freeze_pin, study_pin, runtimes):
    freeze, result = STUDY / "freeze.json", STUDY / "results/study.json"
    require(digest(freeze) == freeze_pin and digest(result) == study_pin, "pinned temperature study")
    method = json.loads(freeze.read_bytes())
    paths = {OWNER / name: pin for name, pin in method["source_sha256"].items()}
    paths.update({STUDY / name: pin for name, pin in method["files_sha256"].items()})
    for path in (Path(__file__).resolve(), result.with_name("first-attempt.json")):
        paths[path] = digest(path)
    paths.update({freeze: freeze_pin, result: study_pin})
    size = sum(path.stat().st_size for path in paths)
    require(size < 8 * 1024**2, "bounded temperature export")
    entry = str((STUDY / "run_temperature.py").relative_to(ROOT))
    with TemporaryDirectory(prefix="en01-temperature-proof-", dir="/private/tmp") as directory:
        stage = Path(directory)
        for src, pin in paths.items():
            path = src.relative_to(ROOT)
            require(src.resolve() == src and src.is_relative_to(OWNER) and ".git" not in path.parts
                    and digest(src) == pin, "confined verified export member")
            dst = stage / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            require(digest(dst) == pin, "matching export bytes")
        require(not any(stage.rglob(".git")), "Gitless temperature export")

        def action(name, freeze_arg=freeze_pin, study_arg=study_pin):
            command = [runtimes[name], "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), entry, name,
                       "--freeze-sha256", freeze_arg, "--study-sha256", study_arg]
            return subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=420)

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, raw = pool.map(action, ("replay", "audit"))
        require(replay.returncode == raw.returncode == 0, replay.stderr + raw.stderr)
        audit = json.loads(raw.stdout)
        require(audit["status"] == "PASS" and replay.stdout.strip() == audit["study_sha256"] == study_pin,
                "byte-identical temperature replay and independent proof")
        bad_freeze = action("replay", freeze_arg="0"*64)
        bad_study = action("audit", study_arg="0"*64)
        require(bad_freeze.returncode != 0 and "pinned temperature method" in bad_freeze.stderr
                and bad_study.returncode != 0 and "pinned temperature outcome" in bad_study.stderr,
                "incorrect digests refused")

        staged = stage / result.relative_to(ROOT)
        changed = json.loads(staged.read_bytes())
        charts = [item["pairwise_tie_offsets_C"] for item in changed["comparisons"].values()]
        c, key = next((chart, key) for chart in charts for key, roots in chart.items() if roots)
        c[key] = []
        staged.unlink()
        staged.write_text(json.dumps(changed), encoding="utf-8")
        bad_tie = action("audit", study_arg=digest(staged))
        require(bad_tie.returncode != 0 and "independent complete pairwise temperature ties" in bad_tie.stderr,
                "missing tie refused with a matching digest")
    require(not stage.exists() and all(digest(src) == pin for src, pin in paths.items()), "export removed")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin,
            "exact_replay": True, "independent_audit": audit, "gitless": True, "logical_bytes": size,
            "source_files": len(paths), "temporary_export_removed": True, "payload_bytes_copied": 0,
            "denial_probes_per_process": 8, "negative_controls": {"wrong_pins": 2, "rehashed_missing_tie": 1},
            "files_sha256": {str(src.relative_to(OWNER)): pin for src, pin in paths.items()},
            "runtimes": {name: subprocess.check_output([p, "--version"], text=True).strip()
                         for name, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
