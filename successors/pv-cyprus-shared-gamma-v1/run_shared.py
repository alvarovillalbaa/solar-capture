"""Enclose the best common-temperature-coefficient profile fit."""

import argparse
from fractions import Fraction as Q
from functools import cache
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
PARENT=HERE.with_name("pv-cyprus-clock-profile-v1")
ATTEMPT=HERE/"results/first-attempt.json"
OUT=HERE/"results/study.json"
METHOD=("README.md","protocol.json","run_shared.py","audit_shared.py","tests/test_shared.py")
sys.path.insert(0,str(PARENT))
import run_profile as predecessor
from run_profile import claim,digest,encode,need,read
sys.path.pop(0)


def bind(p):
    original=read(PARENT/"protocol.json")
    pin=p["profile_freeze_sha256"]
    predecessor.pinned(original,pin)
    need(predecessor.ATTEMPT.read_bytes()==encode(predecessor.marker(pin)) and
         digest(predecessor.OUT)==p["profile_study_sha256"],"immutable profile result")
    return original,predecessor.lineage(original),read(predecessor.OUT)


def midpoint(pair):
    return sum(pair)/2


def classify(lo,hi,target):
    return "target_excluded" if lo>target else ("target_compatible" if hi<=target else "unresolved")


def split_budget(p,fit):
    gamma=tuple(map(Q,p["gamma_range_per_K"]))
    tolerance=Q(p["maximum_residual_bracket_width_W_m2"])
    points={}
    for value in (*gamma,midpoint(gamma)):
        points[value]=fit(value,value)
    cells=[(gamma[0],gamma[1],0,fit(*gamma))]
    for _ in range(p["maximum_bisections"]):
        hi=min(row["minimum_residual_W_m2"] for row in points.values())
        at,row=min(enumerate(cells),key=lambda pair:(pair[1][3]["minimum_residual_W_m2"],pair[1][0]))
        a,b,depth,detail=row
        if hi-detail["minimum_residual_W_m2"]<=tolerance or depth==p["maximum_depth"]:
            break
        middle=midpoint((a,b))
        children=[]
        for left,right in ((a,middle),(middle,b)):
            value=midpoint((left,right))
            points[value]=fit(value,value)
            children.append((left,right,depth+1,fit(left,right)))
        cells[at:at+1]=children
    lo=min(v["minimum_residual_W_m2"] for _,_,_,v in cells)
    best,chosen=min(points.items(),key=lambda item:(item[1]["minimum_residual_W_m2"],item[0]))
    hi=chosen["minimum_residual_W_m2"]
    need(lo<=hi,"ordered global residual bracket")
    return {"status":classify(lo,hi,Q(p["target_residual_W_m2"])),
            "residual_bracket_W_m2":[lo,hi],"best_evaluated_gamma_per_K":best,
            "closed_gamma_cover":[{"interval_per_K":[a,b],"depth":d,"relaxed_fit":fit} for a,b,d,fit in cells],
            "fixed_gamma_fits":[{"gamma_per_K":value,"fit":row} for value,row in sorted(points.items())]}


def solve(p,pin,anchor):
    parent,source,old=anchor
    params=source[0]
    observed=predecessor.from_records(parent,source)
    err=Q(params["power_halfwidth_W"])
    step=Q(params["maximum_scale_step_fraction"])
    floor=Q(params["minimum_adjusted_irradiance_W_m2"])
    data=[]
    for name,role,readings in observed:
        power=[x.powers for x in readings]
        paths=predecessor.graph_closure(power,err,step)
        need(paths is not None,"inherited gain graph")
        data.append((name,role,readings,paths,[x for row in power for x in row]))

    @cache
    def fit(a,b):
        episodes=[]
        for name,role,record,paths,power in data:
            g=[x.g for x in record]
            t=predecessor.temperature_boxes([x.t for x in record],[a,b],Q(params["temperature_halfwidth_K"]))
            episodes.append((name,role,predecessor.sample_constraints(name,g,power,t,paths,err,floor)))
        return predecessor.fit(parent,episodes,list(range(6)),Q(p["bias_cap_W_m2"]),"joint")

    spectrum=split_budget(p,fit)
    original=next(row for row in old["results"] if row["thermal_arm"]=="samplewise" and
                  row["support_name"]=="all_labels" and row["cohort"]=="joint" and
                  Q(row["cap_W_m2"])==Q(p["bias_cap_W_m2"]))
    need(fit(*map(Q,p["gamma_range_per_K"]))["minimum_residual_W_m2"] ==
         Q(original["minimum_residual_W_m2"]),"same root samplewise relaxation")
    return {"study":p["study"],"freeze_sha256":pin,
            "root_samplewise_minimum_W_m2":Q(original["minimum_residual_W_m2"]),
            "episode_count":len(observed)} | spectrum


def manifest(p):
    return {"study":p["study"],"before_first_shared_gamma_scan":True,
            "files_sha256":{f:digest(HERE/f) for f in METHOD}}


def pinned(p,pin):
    path=HERE/"freeze.json"
    need(digest(path)==pin and read(path)==manifest(p),"frozen shared coefficient method")


def marker(pin):
    return {"exclusive_first_capture":True,"freeze_sha256":pin}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("freeze","capture","replay"))
    cli.add_argument("--freeze-sha256")
    args=cli.parse_args()
    p=read(HERE/"protocol.json")
    anchor=bind(p)
    if args.action=="freeze":
        need(not ATTEMPT.exists() and not OUT.exists(),"fresh coefficient study")
        claim(HERE/"freeze.json",manifest(p))
        print(digest(HERE/"freeze.json"))
        return
    pin=args.freeze_sha256
    pinned(p,pin)
    if args.action=="capture":
        ATTEMPT.parent.mkdir(exist_ok=True)
        claim(ATTEMPT,marker(pin))
        claim(OUT,solve(p,pin,anchor))
    else:
        need(ATTEMPT.read_bytes()==encode(marker(pin)),"exclusive shared coefficient capture")
        need(OUT.read_bytes()==encode(solve(p,pin,anchor)),"exact common coefficient replay")
    print(digest(OUT))


if __name__=="__main__":
    main()
