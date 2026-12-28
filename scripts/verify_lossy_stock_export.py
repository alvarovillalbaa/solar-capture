"""Verify the frozen above-cap stock sizing from a bounded source stage."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_capped_dispatch_export import OWNER, ROOT, WRAPPER, digest, require

STUDY = OWNER/"successors/pv-slew-lossy-stock-v1"
RECEIPT = OWNER/"docs/results/2026/11-28/pv-slew-free-dispatch-verification.json"
EXPORT = OWNER/"successors/pv-slew-free-dispatch-v1/results/export-manifest.json"


def verify(freeze_pin,study_pin,runtimes):
    freeze = STUDY/"freeze.json"
    require(digest(freeze)==freeze_pin,"pinned lossy stock method")
    method = json.loads(freeze.read_bytes())
    pin,source_pin = (method[k] for k in ("dispatch_receipt_sha256","dispatch_export_sha256"))
    require(digest(RECEIPT)==pin and digest(EXPORT)==source_pin,"pinned dispatch sources")
    paths = {ROOT/name:h for name,h in json.loads(EXPORT.read_bytes())["files_sha256_from_research_root"].items()}
    paths.update({OWNER/name:h for name,h in json.loads(RECEIPT.read_bytes())["files_sha256"].items()})
    first = STUDY/"results/first-attempt.json"
    tool = Path(__file__).resolve()
    paths.update({RECEIPT:pin,EXPORT:source_pin,freeze:freeze_pin,first:digest(first),tool:digest(tool),
                  STUDY/"results/study.json":study_pin})
    paths.update({STUDY/name:h for name,h in method["files_sha256"].items()})
    for path,h in paths.items():
        require(path.resolve()==path and path.is_relative_to(ROOT) and ".git" not in path.relative_to(ROOT).parts
                and digest(path)==h,"confined checked input")
    size = sum(path.stat().st_size for path in paths)
    require(size<=24*1024**2,"bounded hardlinked input stage")
    with TemporaryDirectory(prefix="en01-lossy-stock-",dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src,h in paths.items():
            dst = stage/src.relative_to(ROOT)
            dst.parent.mkdir(parents=True,exist_ok=True)
            os.link(src,dst)
            require(digest(dst)==h,"pinned staged payload")
        require(not any(stage.rglob(".git")),"Gitless staged files")

        def check(action,runtime):
            entry = str((STUDY/"run_lossy_stock.py").relative_to(ROOT))
            cmd = [runtime,"-I","-S","-B","-c",WRAPPER,str(ROOT),entry,action,
                   "--freeze-sha256",freeze_pin,"--study-sha256",study_pin]
            got = subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=900)
            require(got.returncode==0,got.stderr)
            if action=="audit":
                independent = json.loads(got.stdout)
                require(independent["status"]=="PASS" and independent["study_sha256"]==study_pin,
                        "same independent audit")
                index,label = -1,"study"
            else:
                require(got.stdout.strip()==study_pin,"byte-identical lossy stock replay")
                independent = None
                index,label = -3,"freeze"
            cmd[index] = "0"*64
            bad = subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=30)
            require(bad.returncode!=0 and "pinned" in bad.stderr,"wrong pin rejected")
            return action,independent,f"wrong {label} pin rejected"

        audit,controls = None,{}
        with ThreadPoolExecutor(max_workers=2) as pool:
            tasks = [pool.submit(check,action,runtime) for action,runtime in runtimes.items()]
            for task in as_completed(tasks):
                action,independent,label = task.result()
                if independent is not None:
                    audit = independent
                controls[action] = label
                print(f"Gitless lossy stock {action} passed",file=sys.stderr,flush=True)
    require(audit is not None and not stage.exists() and all(digest(src)==h for src,h in paths.items()),
            "stage removed and inputs retained")
    return {"status":"PASS","freeze_sha256":freeze_pin,"study_sha256":study_pin,"byte_identical_replay":True,
            "independent_audit":audit,"wrong_pin_controls":controls,"source_files":len(paths),"logical_bytes":size,
            "payload_bytes_copied":0,"temporary_export_removed":True,"gitless":True,"denial_probes_per_process":8,
            "files_sha256_from_research_root":{str(p.relative_to(ROOT)):h for p,h in paths.items()},
            "runtimes":{k:subprocess.check_output([p,"--version"],text=True).strip() for k,p in runtimes.items()}}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    cli.add_argument("--replay-python",required=True)
    cli.add_argument("--audit-python",default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256,args.study_sha256,
                            {"replay":args.replay_python,"audit":args.audit_python}),sort_keys=True,indent=2))
