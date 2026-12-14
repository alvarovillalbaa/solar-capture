"""Verify standby witnesses with a bounded Gitless stage and pinned inputs."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from run_standby import FREEZE, HERE, OUT, OWNER, ROOT, bind, digest, load, need

sys.path.insert(0, str(OWNER / "scripts"))
from verify_capped_dispatch_export import WRAPPER


def verify(freeze_pin, study_pin, runtimes):
    *_, method = bind()
    need(digest(FREEZE) == freeze_pin and load(FREEZE) == method, "pinned standby method")
    first = OUT / "first-attempt.json"
    tool = OWNER / "scripts/verify_capped_dispatch_export.py"
    files = method["source_sha256"] | {str((HERE/n).relative_to(ROOT)): h for n,h in method["files_sha256"].items()}
    files.update({str(p.relative_to(ROOT)): h for p,h in ((FREEZE, freeze_pin), (OUT / "study.json", study_pin),
                                                           (first, digest(first)), (tool, digest(tool)))})
    owners = {"solar-capture", "energy-orchestration"}
    size = 0
    for path, expected in files.items():
        source = ROOT / path
        rel = source.relative_to(ROOT)
        need(source.resolve() == source and ".git" not in rel.parts and rel.parts[0] in owners
             and (rel.parts[0] == "solar-capture" or source.suffix == ".json") and digest(source) == expected,
             "confined pinned source or cross-owner JSON")
        size += source.stat().st_size
    need(size < 24*1024**2, "bounded input stage")
    with TemporaryDirectory(prefix="en01-standby-grid-", dir="/private/tmp") as name:
        stage = Path(name)
        for path, expected in files.items():
            dst = stage / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(ROOT / path, dst)
            need(digest(dst) == expected, "identical staged sources")
        need({p.name for p in stage.iterdir()} == owners and not any(stage.rglob(".git")), "two Gitless source owners")

        def verify_action(action):
            entry = str((HERE / "run_standby.py").relative_to(ROOT))
            cmd = [runtimes[action], "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), entry, action,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            good = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=240)
            need(good.returncode == 0, good.stderr)
            cmd[-1] = "0" * 64
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            need(bad.returncode != 0 and "pinned standby result" in bad.stderr, "incorrect study hash refused")
            return good.stdout.strip()

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, report = pool.map(verify_action, ("replay", "audit"))
    audit = json.loads(report)
    need(replay == study_pin and audit["status"] == "PASS" and audit["study_sha256"] == study_pin,
         "byte-identical replay and independent exact audit")
    need(not stage.exists() and all(digest(ROOT / p) == h for p,h in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin,
            "byte_identical_replay": True, "independent_audit": audit, "gitless": True,
            "wrong_study_hash_rejected_by": list(runtimes), "denial_probes_per_process": 8,
            "source_files": len(files), "logical_bytes": size, "payload_bytes_copied": 0,
            "temporary_export_removed": True, "files_sha256_from_research_root": files,
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k,p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
