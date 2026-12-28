"""Reproduce capped PV dispatch in a bounded Gitless source export."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

OWNER = Path(__file__).resolve().parents[1]
ROOT = OWNER.parent
NEW = OWNER / "successors/pv-slew-capped-dispatch-v1"
UPSTREAM = OWNER / "successors/pv-slew-free-dispatch-v1/results/export-manifest.json"
RECEIPT = OWNER / "docs/results/2026/11-28/pv-slew-free-dispatch-verification.json"
ACCOUNTING = OWNER / "scripts/audit_capped_energy_ledger.py"

WRAPPER = r'''
import os, pathlib, runpy, socket, sys
original, entry, *args = sys.argv[1:]
root = pathlib.Path(original)
script = pathlib.Path(entry).resolve()
sys.path.insert(0, str(script.parent))

def original_path(path):
    return isinstance(path, (str, bytes, os.PathLike)) and pathlib.Path(os.fsdecode(path)).resolve().is_relative_to(root)

def guard(event, args):
    if event.startswith('socket.') or event in ('os.system', 'subprocess.Popen', 'os.posix_spawn', 'os.fork'):
        raise PermissionError(event)
    if event in ('os.mkdir', 'os.remove', 'os.rmdir', 'os.rename', 'os.link', 'os.symlink', 'os.chmod', 'os.truncate', 'os.utime'):
        raise PermissionError(event)
    if event == 'open':
        path, _, flags = args
        if original_path(path) or flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
            raise PermissionError(event)
    if event in ('os.listdir', 'os.scandir') and original_path(args[0]):
        raise PermissionError(event)
    if event == 'import' and args[0].split('.')[0] in ('scipy', 'numpy'):
        raise PermissionError(event)

sys.addaudithook(guard)
probes = (
    lambda: socket.socket(),
    lambda: socket.getaddrinfo('example.invalid', 443),
    lambda: (root / 'README.md').read_bytes(),
    lambda: pathlib.Path('probe-write').write_bytes(b'probe'),
    lambda: pathlib.Path('probe-dir').mkdir(),
    lambda: os.system(':'),
    lambda: __import__('scipy'),
    lambda: __import__('numpy'),
)
for probe in probes:
    try:
        probe()
    except PermissionError:
        continue
    raise RuntimeError('isolation probe allowed')
sys.argv = [str(script), *args]
runpy.run_path(str(script), run_name='__main__')
'''


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def inputs(pins):
    receipt_pin = "23afb20bc1e8cdcc40e3c169b98a4a0759590e0d8c50f56345bbe36932bf53ce"
    require(digest(UPSTREAM) == "68bf5cde666c29fc2a947011812879c7e3383a652b8775497bb52ce72f9a37c6"
            and digest(RECEIPT) == receipt_pin, "pinned producer inputs")
    files = {ROOT / name: pin for name, pin in json.loads(UPSTREAM.read_text())["files_sha256_from_research_root"].items()}
    files.update({OWNER / name: pin for name, pin in json.loads(RECEIPT.read_text())["files_sha256"].items()})
    files[RECEIPT] = receipt_pin
    files[NEW / "freeze.json"] = pins[0]
    files[NEW / "results/study.json"] = pins[1]
    files[NEW / "results/proposals.ndjson.gz"] = pins[2]
    files[NEW / "results/first-attempt.json"] = digest(NEW / "results/first-attempt.json")
    files.update({NEW / name: pin for name, pin in json.loads((NEW / "freeze.json").read_text())["files_sha256"].items()})
    files[ACCOUNTING] = digest(ACCOUNTING)
    return files


def verify(python, pins):
    files = inputs(pins)
    logical = sum(p.stat().st_size for p in files)
    require(logical < 24 * 1024**2, "bounded staged source list")
    controls = []
    with TemporaryDirectory(prefix="en01-capped-proof-", dir="/private/tmp") as name:
        stage = Path(name)
        for path, expected in files.items():
            require(path.resolve() == path and path.is_relative_to(ROOT), f"confined source path {path}")
            require(digest(path) == expected, f"unchanged source {path}")
            dest = stage / path.relative_to(ROOT)
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.link(path, dest)
            require(digest(dest) == expected, f"unchanged staged bytes {dest}")
        require(not any(path.name == ".git" for path in stage.rglob(".git")), "Gitless staged sources")
        entry = (NEW / "run_capped.py").relative_to(ROOT)
        pin_arguments = [arg for label, pin in zip(("freeze", "study", "proposal"), pins, strict=True)
                         for arg in (f"--{label}-sha256", pin)]
        for action, interpreter in python.items():
            cmd = [interpreter, "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), str(entry), action, *pin_arguments]
            result = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=240)
            require(result.returncode == 0, result.stderr)
            if action == "replay":
                require(result.stdout.strip() == pins[1], "byte-identical replay")
                wrong = cmd.copy()
                wrong[-5] = "0" * 64
                rejection = subprocess.run(wrong, cwd=stage, text=True, capture_output=True, timeout=20)
                require(rejection.returncode != 0 and "pinned capped dispatch method" in rejection.stderr, "wrong freeze refusal")
                controls.append("wrong freeze")
            else:
                audit = json.loads(result.stdout)
                require(audit["status"] == "PASS" and audit["study_sha256"] == pins[1] and audit["proposal_sha256"] == pins[2],
                        "pinned independent audit")
                wrong = cmd.copy()
                wrong[-1] = "0" * 64
                rejection = subprocess.run(wrong, cwd=stage, text=True, capture_output=True, timeout=20)
                require(rejection.returncode != 0 and "pinned capped capture" in rejection.stderr, "wrong proposal refusal")
                controls.append("wrong proposals")
        cmd = [python["audit"], "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), str(ACCOUNTING.relative_to(ROOT)), *pin_arguments]
        result = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=240)
        require(result.returncode == 0, result.stderr)
        accounting = json.loads(result.stdout)
        require(accounting["status"] == "PASS" and accounting["study_sha256"] == pins[1] and accounting["proposal_sha256"] == pins[2],
                "pinned independent energy balance")
    require(not stage.exists() and all(digest(p) == v for p, v in files.items()), "removed stage with unchanged owner inputs")
    return {"status": "PASS", "gitless": True, "byte_identical_replay": True, "independent_audit": audit,
            "energy_accounting_audit": accounting,
            "logical_bytes": logical, "payload_bytes_copied": 0, "temporary_tree_removed": True,
            "runtimes": {k: subprocess.check_output([v, "--version"], text=True).strip() for k, v in python.items()},
            "denial_probes_per_execution": 8, "negative_pin_controls": controls,
            "files_sha256_from_research_root": {str(p.relative_to(ROOT)): h for p, h in files.items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay-python", required=True)
    parser.add_argument("--audit-python", default=sys.executable)
    for label in ("freeze", "study", "proposal"):
        parser.add_argument(f"--{label}-sha256", required=True)
    args = parser.parse_args()
    result = verify({"replay": args.replay_python, "audit": args.audit_python},
                    (args.freeze_sha256, args.study_sha256, args.proposal_sha256))
    print(json.dumps(result, sort_keys=True, indent=2))
