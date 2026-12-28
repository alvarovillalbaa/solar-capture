"""Verify the frozen capacity enclosure from its recorded proposals."""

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

STUDY = OWNER / "successors/pv-slew-stock-reoptimization-v1.1"
PRIOR = OWNER / "successors/pv-slew-stock-reoptimization-v1"
RECEIPT = OWNER / "docs/results/2026/12-02/pv-slew-lossy-stock-verification.json"


def verify(freeze_pin, study_pin, proposal_pin, runtimes):
    freeze = STUDY / "freeze.json"
    require(digest(freeze) == freeze_pin, "pinned reoptimization method")
    method = json.loads(freeze.read_bytes())
    pin = method["parent_receipt_sha256"]
    require(digest(RECEIPT) == pin, "pinned fixed-profile verification")
    parent = json.loads(RECEIPT.read_bytes())["files_sha256_from_research_root"]
    first = STUDY / "results/first-attempt.json"
    proposals = STUDY / "results/proposals.json.gz"
    require(digest(proposals) == proposal_pin, "pinned captured proposals")
    captured = json.loads(gzip.decompress(proposals.read_bytes()))
    files = {ROOT / n: h for n, h in parent.items()}
    files.update({STUDY / n: h for n, h in method["files_sha256"].items()})
    for key in ("prior_files_sha256", "prior_method_files_sha256"):
        files.update({PRIOR / n: h for n, h in method[key].items()})
    tool = Path(__file__).resolve()
    files.update({RECEIPT: pin, freeze: freeze_pin, STUDY / "results/study.json": study_pin,
                  proposals: proposal_pin, first: digest(first), tool: digest(tool)})
    for i, record in enumerate(captured, 1):
        p = STUDY / f"results/trial-{i}.json.gz"
        require(json.loads(gzip.decompress(p.read_bytes())) == record, "split trial matches first capture")
        files[p] = digest(p)
    for path, h in files.items():
        require(path.resolve() == path and path.is_relative_to(ROOT) and ".git" not in path.relative_to(ROOT).parts
                and digest(path) == h, "confined verified input")
    size = sum(path.stat().st_size for path in files)
    require(size <= 24*1024**2, "bounded hardlinked input stage")
    with TemporaryDirectory(prefix="en01-stock-reopt-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, h in files.items():
            path = stage / src.relative_to(ROOT)
            path.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, path)
            require(digest(path) == h, "pinned staged payload")
        require(not any(stage.rglob(".git")), "Gitless source stage")
        entry = str((STUDY / "run_split.py").relative_to(ROOT))

        def verify_action(action):
            cmd = [runtimes[action], "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), entry, action,
                   "--freeze-sha256", freeze_pin, "--proposal-sha256", proposal_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=600)
            require(got.returncode == 0, got.stderr)
            if action == "audit":
                result = json.loads(got.stdout)
                require(result["status"] == "PASS" and result["study_sha256"] == study_pin, "independent capacity audit")
                index = -3
            else:
                require(got.stdout.strip() == study_pin, "byte-identical capacity replay")
                result = None
                index = -1
            cmd[index] = "0"*64
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            require(bad.returncode != 0 and "pinned" in bad.stderr, "incorrect input pin refused")
            return result

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, audit = pool.map(verify_action, ("replay", "audit"))
    require(replay is None and audit is not None and not stage.exists()
            and all(digest(path) == h for path, h in files.items()), "stage removed and inputs retained")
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
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256, args.proposal_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
