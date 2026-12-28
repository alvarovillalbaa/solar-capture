"""Fit bounded common clock biases with independently adjustable irradiance."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
import sys

from linear import cut_solve, scalar

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PRIOR = HERE.with_name("pv-cyprus-irradiance-bias-v1")
RECEIPT = OWNER/"docs/results/2026/11-27/pv-cyprus-irradiance-bias-verification.json"
ATTEMPT = HERE/"results/first-attempt.json"
OUT = HERE/"results/study.json"
METHOD = ("README.md","protocol.json","linear.py","run_profile.py","audit_profile.py","tests/test_profile.py")
sys.path.insert(0,str(PRIOR))
import run as earlier
from bias import graph_closure, temperature_boxes
from run import claim, digest, encode, need, read
sys.path.pop(0)


def lineage(p):
    need(digest(RECEIPT)==p["irradiance_bias_receipt_sha256"], "pinned magnitude owner receipt")
    rec=read(RECEIPT)
    need(rec["status"]=="PASS" and rec["study"]=="en01/pv-cyprus-irradiance-bias/1.0.0", "accepted parent")
    earlier.check_pins(rec["files_sha256"])
    parameters=read(PRIOR/"protocol.json")
    pin=rec["freeze_sha256"]
    previous=earlier.replay_input(parameters,pin,rec["files_sha256"][str(earlier.RESULT.relative_to(OWNER))])
    _,raw,header=earlier.bind(parameters)
    if set(p["thermal_arms"])!=set(parameters["gamma_arms_per_K"]):
        raise ValueError("retained thermal arms")
    return parameters,raw,header,previous


def from_records(p,source):
    params,raw,header,_=source
    current=earlier.read_raw(raw,header)
    groups=earlier.roster(params,current)
    episodes=[]
    for stage,indices in groups.items():
        role="august" if stage=="discovery" else "june"
        for i in indices:
            status,pack=earlier.episode(params,current,i)
            need(status is None and [x.stamp.strftime("%H:%M") for x in pack]==p["clock_labels"],
                 "complete inherited episode and labels")
            episodes.append((current[i].stamp.isoformat(),role,pack))
    return episodes


def sample_constraints(name, lights, powers, temp, paths, err, floor):
    fields=[]
    for index,g in enumerate(lights):
        fields.append((f"{name}/support/{index}",((index,Q(-1)),),Q(-1),g-floor))
    for i,start in enumerate(powers):
        for j,finish in enumerate(powers):
            u,v=i//2,j//2
            a=(finish-err)*temp[u][0]/(paths[i][j]*(start+err)*temp[v][1])
            label=f"{name}/pair/{i}/{j}"
            fields.append((label+"/linear",((u,a),(v,Q(-1))),-(1+a),lights[v]-a*lights[u]))
            fields.append((label+"/floor",((v,Q(-1)),),Q(-1),lights[v]-a*floor))
    return fields


def row_slack(row,bias,residual):
    _,coeff,rate,ceiling=row
    return ceiling-rate*residual-sum(bias[j]*coeff for j,coeff in coeff)


def bounds(support, cap, ceiling):
    names=[f"bias_cap/{j}" for j in support]+["residual_nonnegative"]
    return [(name,tuple(Q(i==j) for j in range(len(names))),2*cap if i<len(support) else ceiling)
            for i,name in enumerate(names)]


def reparameterize(line,support,cap,ceiling):
    name,coeff,rate,value=line
    order={j:i for i,j in enumerate(support)}
    axis=[Q(0)]*(len(support)+1)
    for j,c in coeff:
        if j in order:
            axis[order[j]]+=c
    axis[-1]=-rate
    return name,tuple(axis),value+cap*sum(axis[:-1])-rate*ceiling


def coverage(episodes,bias,residual):
    return {month:[name for name,m,rows in episodes
                   if m==month and all(row_slack(r,bias,residual)>=0 for r in rows)]
            for month in ("august","june")}


def fit(p, episodes, support, cap, cohort):
    ceiling=Q(p["constructive_residual_ceiling_W_m2"])
    chosen=[r for _,month,rows in episodes if cohort=="joint" or month=="august" for r in rows]
    box=bounds(support,cap,ceiling)
    rows=[reparameterize(row,support,cap,ceiling) for row in chosen]
    need(all(b>=0 for _,_,b in rows), "constructive residual ceiling")
    objective=[Q(0)]*len(support)+[Q(1)]
    x, dual, cuts=cut_solve(box,rows,objective,p["maximum_constraint_rounds"])
    lookup={name:(coeff,value) for name,coeff,value in box+rows}
    need(all(v>=0 for v in dual.values()) and
         sum(lookup[name][1]*v for name,v in dual.items())==x[-1] and all(
         sum(lookup[name][0][j]*v for name,v in dual.items())>=o for j,o in enumerate(objective)),
         "global exact dual optimum")
    need(all(v>=0 for v in x) and all(scalar(a,x)<=b for _,a,b in box+rows), "exact primal optimum")
    b=[Q(0)]*6
    for j,u in zip(support,x[:-1],strict=True):
        b[j]=u-cap
    r=ceiling-x[-1]
    return {"support":support,"cap_W_m2":cap,"cohort":cohort,"profile_W_m2":b,
            "minimum_residual_W_m2":r,"dual":dual,"cuts":cuts,
            "covered_at_minimum":coverage(episodes,b,r),
            "covered_at_registered_residual":coverage(episodes,b,Q(p["residual_reference_W_m2"]))}


def cases(p):
    for cap in map(Q,p["common_clock_bias_caps_W_m2"]):
        for support,ordinals in (p["supports"].items() if cap else [("zero",[])]):
            for cohort in p["fit_cohorts"]:
                yield cap,support,ordinals,cohort


def solve(p,pin,source):
    params,_,_,old=source
    locations=from_records(p,source)
    dp=Q(params["power_halfwidth_W"])
    step=Q(params["maximum_scale_step_fraction"])
    floor=Q(params["minimum_adjusted_irradiance_W_m2"])
    rows=[]
    for arm in p["thermal_arms"]:
        episodes=[]
        gamma=list(map(Q,params["gamma_arms_per_K"][arm]))
        for name,role,values in locations:
            powers=[v.powers for v in values]
            paths=graph_closure(powers,dp,step)
            need(paths is not None,"no infeasible standalone scale graph")
            temp=temperature_boxes([v.t for v in values],gamma,Q(params["temperature_halfwidth_K"]))
            fields=sample_constraints(name,[v.g for v in values],[q for row in powers for q in row],
                                      temp,paths,dp,floor)
            episodes.append((name,role,fields))
        for cap,shape,selected,group in cases(p):
            rows.append({"thermal_arm":arm,"support_name":shape} | fit(p,episodes,selected,cap,group))
    need(len(rows)==40 and len(locations)==48, "complete registered fits and control roles")
    return {"study":p["study"],"freeze_sha256":pin,"episode_roles":[[x,y] for x,y,_ in locations],
            "source_study":old["study"],"results":rows}


def frozen(p):
    return {"study":p["study"],"before_first_clock_profile":True,
            "files_sha256":{f:digest(HERE/f) for f in METHOD}}


def pinned(p,pin):
    freeze=HERE/"freeze.json"
    need(digest(freeze)==pin and read(freeze)==frozen(p),"frozen clock-profile method")


def marker(pin):
    return {"exclusive_first_capture":True,"freeze_sha256":pin}


def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("action",choices=("freeze","capture","replay"))
    args.add_argument("--freeze-sha256")
    run=args.parse_args()
    p=read(HERE/"protocol.json")
    parent=lineage(p)
    if run.action=="freeze":
        need(not ATTEMPT.exists() and not OUT.exists(),"fresh version")
        claim(HERE/"freeze.json",frozen(p))
        print(digest(HERE/"freeze.json"))
        return
    pin=run.freeze_sha256
    pinned(p,pin)
    if run.action=="capture":
        ATTEMPT.parent.mkdir(exist_ok=True)
        claim(ATTEMPT,marker(pin))
        claim(OUT,solve(p,pin,parent))
    else:
        need(ATTEMPT.read_bytes()==encode(marker(pin)),"exclusive first profile attempt")
        need(OUT.read_bytes()==encode(solve(p,pin,parent)),"exact clock-profile replay")
    print(digest(OUT))


if __name__=="__main__":
    main()
