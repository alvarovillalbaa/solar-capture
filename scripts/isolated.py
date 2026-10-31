"""Verify gitless exports in isolated mode with network use denied."""

import argparse
from pathlib import Path
import runpy
import sys

p = argparse.ArgumentParser()
p.add_argument("--contracts-src", type=Path, required=True)
p.add_argument("--dependency-site", type=Path, required=True)
args = p.parse_args()
root = Path(__file__).resolve().parents[1]
sys.path.extend([str(root), str(root / "src"), str(args.contracts_src.resolve()), str(args.dependency_site.resolve())])


def guard(name, arguments):
    if name in ["socket.connect", "socket.getaddrinfo", "socket.bind"]:
        raise RuntimeError("Network denied for source-export proof")


sys.addaudithook(guard)
runpy.run_path(str(root / "scripts/verify.py"), run_name="__main__")
