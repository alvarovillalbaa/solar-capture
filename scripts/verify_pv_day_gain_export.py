"""Replay date-correlated PV gain bounds in a network-denied Gitless export."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction as Q
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_capped_dispatch_export import OWNER, ROOT, WRAPPER, digest, require

STUDY = OWNER / "successors/pv-lab-day-gain-v1"


def verify(freeze_pin, study_pin, runtimes):
    freeze,result = STUDY / "freeze.json",STUDY / "results/study.json"
    require(digest(freeze)==freeze_pin and digest(result)==study_pin,"pinned PV date gain inputs")
    method = json.loads(freeze.read_bytes())
    paths = {OWNER / name:pin for name,pin in method["source_sha256"].items()}
    paths.update({STUDY / name:pin for name,pin in method["files_sha256"].items()})
    here = Path(__file__).resolve()
    extras = (here,here.with_name("verify_capped_dispatch_export.py"),result.with_name("first-attempt.json"))
    paths.update({p:digest(p) for p in extras})
    paths.update({freeze:freeze_pin,result:study_pin})
    size = sum(path.stat().st_size for path in paths)
    require(size < 8*1024**2,"bounded export")
    entry = str((STUDY / "run_day_gain.py").relative_to(ROOT))

    with TemporaryDirectory(prefix="en01-date-gain-proof-",dir="/private/tmp") as directory:
        stage = Path(directory)
        for src,pin in paths.items():
            path = src.relative_to(ROOT)
            require(src.resolve()==src and src.is_relative_to(OWNER) and ".git" not in path.parts
                    and digest(src)==pin,"confined exact input")
            dst = stage / path
            dst.parent.mkdir(parents=True,exist_ok=True)
            os.link(src,dst)
            require(digest(dst)==pin,"matching staged bytes")
        require(not any(stage.rglob(".git")),"Gitless export")

        def action(name, freeze_arg=freeze_pin, study_arg=study_pin):
            command = [runtimes[name],"-I","-S","-B","-c",WRAPPER,str(ROOT),entry,name,
                       "--freeze-sha256",freeze_arg,"--study-sha256",study_arg]
            return subprocess.run(command,cwd=stage,text=True,capture_output=True,timeout=420)

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay,raw = pool.map(action,("replay","audit"))
        require(replay.returncode==raw.returncode==0,replay.stderr+raw.stderr)
        audit = json.loads(raw.stdout)
        require(audit["status"]=="PASS" and replay.stdout.strip()==audit["study_sha256"]==study_pin,
                "identical date gain study and independent threshold audit")
        bad_freeze = action("replay",freeze_arg="0"*64)
        bad_study = action("audit",study_arg="0"*64)
        require(bad_freeze.returncode!=0 and "pinned PV date gain method" in bad_freeze.stderr
                and bad_study.returncode!=0 and "pinned PV date gain outcome" in bad_study.stderr,"incorrect pins refused")

        staged = stage / result.relative_to(ROOT)
        changed = json.loads(staged.read_bytes())
        card = changed["analysis"]["instantaneous_point_gain"]["all"]["comparisons"]["watts"]["thresholds"]["one_date"]
        for day,gain in card["gain_errors_by_date"].items():
            card["gain_errors_by_date"][day] = str(-Q(gain))
        staged.unlink()
        staged.write_text(json.dumps(changed),encoding="utf-8")
        bad_witness = action("audit",study_arg=digest(staged))
        require(bad_witness.returncode!=0 and "literal witness errors tie the two maps" in bad_witness.stderr,
                "wrong gain direction rejected even with a matching digest")
    require(not stage.exists() and all(digest(src)==pin for src,pin in paths.items()),"export removed and inputs retained")
    return {"status":"PASS","freeze_sha256":freeze_pin,"study_sha256":study_pin,
            "exact_replay":True,"independent_audit":audit,"gitless":True,
            "source_files":len(paths),"logical_bytes":size,"temporary_export_removed":True,"payload_bytes_copied":0,
            "denial_probes_per_process":8,"negative_controls":{"wrong_freeze_and_study_pins":2,"rehashed_wrong_gain_direction":1},
            "files_sha256":{str(src.relative_to(OWNER)):pin for src,pin in paths.items()},
            "runtimes":{name:subprocess.check_output([p,"--version"],text=True).strip() for name,p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    cli.add_argument("--replay-python",required=True)
    cli.add_argument("--audit-python",default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256,args.study_sha256,
                            {"replay":args.replay_python,"audit":args.audit_python}),sort_keys=True,indent=2))
