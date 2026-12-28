"""Version and check the energy-defined recovery counts."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
PARENT = HERE.with_name("pv-slew-losses-v1")
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"
METHOD = ("README.md","protocol.json","recount.py","tests/test_recount.py")


def need(value, message):
    if not value:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encoded(value):
    return (json.dumps(value,sort_keys=True,separators=(",",":"),default=str)+"\n").encode()


def claim(path, value):
    with path.open("xb") as out:
        out.write(encoded(value))


def bind():
    plan = load(HERE/"protocol.json")
    files = {"freeze":PARENT/"freeze.json","study":PARENT/"results/study.json","audit":PARENT/"results/audit.json"}
    for key,path in files.items():
        need(digest(path)==plan[f"parent_{key}_sha256"], f"pinned source {key}")
    parent = load(files["freeze"])
    captured, audit = load(files["study"]),load(files["audit"])
    need(parent["study"]==captured["study"] and captured["freeze_sha256"]==plan["parent_freeze_sha256"] and
         captured["status"]==audit["status"]=="PASS" and audit["study_sha256"]==plan["parent_study_sha256"] and
         all(digest(PARENT/path)==pin for path,pin in parent["files_sha256"].items()), "accepted first-capture dispatch proof")
    freeze = {"study":plan["study"],"parent_study_sha256":plan["parent_study_sha256"],
              "parent_audit_sha256":plan["parent_audit_sha256"],"files_sha256":{n:digest(HERE/n) for n in METHOD}}
    return captured,load(PARENT/"protocol.json")["grid"],freeze


def corrected(parent, grid):
    report, changed = {},{}
    for arm,groups in parent["summary"].items():
        report[arm],changed[arm] = {},{}
        for eta,old in groups.items():
            records = [(r,r["results"][arm][eta]) for r in parent["rows"]]
            added = [[r["date"],r["start_quarter"]] for r,item in records
                     if item["coefficient_ticks"][0]!=grid and Q(item["witness_loss_Wh"])==0]
            report[arm][eta] = old|{"full_runs_witnessed":old["full_runs_witnessed"]+len(added),
                                    "full_runs_open":old["full_runs_open"]-len(added)}
            changed[arm][eta] = added
    return report,changed


def check(parent, grid, result):
    checked = 0
    for arm,groups in result["summary"].items():
        for eta,new in groups.items():
            old = parent["summary"][arm][eta]
            restored = []
            success = impossible = 0
            for row in parent["rows"]:
                item = row["results"][arm][eta]
                tick = item["coefficient_ticks"][0]
                target = row["target_mW_bins"]*grid
                achieved = target-row["unbuffered_loss_mW_bins"]*(grid-tick)
                loss = Q(target-achieved,360000*grid)
                bound = Q(item["necessary_loss_Wh"])
                need(0<=bound<=loss==Q(item["witness_loss_Wh"]), "closed proof of achieved energy")
                success += achieved==target
                impossible += bound>0
                if achieved==target and tick<grid:
                    restored.append([row["date"],row["start_quarter"]])
                checked += 1
            need(result["added_full_runs"][arm][eta]==restored and
                 (new["full_runs_witnessed"],new["full_runs_excluded"],new["full_runs_open"])==
                 (success,impossible,len(parent["rows"])-success-impossible), "independent energy classification")
            need(all(v==old[k] for k,v in new.items() if k not in ("full_runs_witnessed","full_runs_open")),
                 "unchanged quantitative energy claims")
    return {"status":"PASS","run_cases_checked":checked}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    parent,grid,freeze = bind()
    if args.mode=="seal":
        need(not OUT.exists(),"fresh correction version")
        claim(FREEZE,freeze)
        print(digest(FREEZE))
        return
    pin = args.freeze_sha256
    need(digest(FREEZE)==pin and load(FREEZE)==freeze,"externally pinned recovery correction")
    marker = {"study":freeze["study"],"freeze_sha256":pin,"exclusive_first_capture":True}
    path = OUT/"study.json"
    if args.mode=="capture":
        OUT.mkdir()
        claim(OUT/"first-attempt.json",marker)
    else:
        need(load(OUT/"first-attempt.json")==marker and digest(path)==args.study_sha256,
             "externally pinned recovery count outcome")
    if args.mode=="audit":
        result = load(path)
        need(result["status"]=="PASS" and all(result[k]==v for k,v in marker.items()),
             "same corrected outcome")
        print(encoded(check(parent,grid,result)|{"study_sha256":args.study_sha256}).decode(),end="")
        return
    summary,changed = corrected(parent,grid)
    result = {"status":"PASS",**marker,"summary":summary,"added_full_runs":changed}
    check(parent,grid,result)
    if args.mode=="capture":
        claim(path,result)
    else:
        need(path.read_bytes()==encoded(result),"byte-identical corrected recovery counts")
    print(digest(path))


if __name__=="__main__":
    main()
