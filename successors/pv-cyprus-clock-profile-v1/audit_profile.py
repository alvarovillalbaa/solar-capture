"""Independently audit the full episode systems and sparse LP duals."""

import argparse
from collections import Counter
from datetime import timedelta
from fractions import Fraction as Q
from itertools import product
import sys

from run_profile import ATTEMPT,HERE,OUT,PRIOR,digest,encode,lineage,marker,need,pinned,read

sys.path.insert(0,str(PRIOR))
from audit import read_source,via_path_length
sys.path.pop(0)


def observed(p,upstream):
    params,path,header,parent=upstream
    readings=read_source(path,header)
    need(len(readings)==params["source_rows"],"full publisher tape")
    records=[]
    for entry in parent["episodes"]:
        i=entry["issue_source_row"]
        stamp=readings[i][0]
        take=[readings[i+j] for j in params["offsets_from_issue_in_labels"]]
        need(stamp.isoformat()==entry["issue_label"] and all(
             r[0]==stamp+timedelta(seconds=k*params["label_period_s"]) and r[0].date()==stamp.date()
             for r,k in zip(take,params["offsets_from_issue_in_labels"],strict=True)) and
             [t[0].strftime("%H:%M") for t in take]==p["clock_labels"] and entry["support_refusal"] is None,
             "independently reconstructed retained role")
        group="august" if entry["cohort"]=="discovery" else "june"
        need(stamp.month==(8 if group=="august" else 6),"same calendar context")
        records.append((stamp.isoformat(),group,take))
    need(Counter(m for _,m,_ in records)=={"august":18,"june":30}, "same two cohort denominators")
    return records


def constraint_bundle(params,arm,episodes):
    err=Q(params["power_halfwidth_W"])
    k=Q(params["temperature_halfwidth_K"])
    floor=Q(params["minimum_adjusted_irradiance_W_m2"])
    step=Q(params["maximum_scale_step_fraction"])
    gamma=list(map(Q,params["gamma_arms_per_K"][arm]))
    groups={}
    for name,month,rows in episodes:
        light=[r[1] for r in rows]
        temperature=[]
        for _,_,t,_ in rows:
            vals=[1+c*(t-25+d) for c,d in product(gamma,(-k,k))]
            temperature.append((min(vals),max(vals)))
        power=[p for row in rows for p in row[3]]
        distance=via_path_length(power,err,step)
        need(distance is not None,"admitted independent scale graph")
        factors=[[(pv-err)/(pu+err)/step_gain*temperature[i//2][0]/temperature[j//2][1]
                  for j,(pv,step_gain) in enumerate(zip(power,walk,strict=True))]
                 for i,(pu,walk) in enumerate(zip(power,distance,strict=True))]
        groups[name]=(month,light,temperature,power,distance,factors)
    return groups,err,step,floor


def min_for_episode(light,profile,factors,floor):
    adjusted=[a+b for a,b in zip(light,profile,strict=True)]
    req=max(Q(0),floor-min(adjusted))
    for i,row in enumerate(factors):
        for j,a in enumerate(row):
            v=adjusted[j//2]
            req=max(req,a*floor-v,(a*adjusted[i//2]-v)/(1+a))
    return req


def feasible_assignment(rows,profile,radius,err,step,floor):
    _,g,temp,power,distance,_=rows
    box=[(max(floor,x+b-radius),x+b+radius) for x,b in zip(g,profile,strict=True)]
    ceilings=[(v+err)/(box[i//2][0]*temp[i//2][0]) for i,v in enumerate(power)]
    scales=[min(distance[i][j]*v for i,v in enumerate(ceilings)) for j in range(len(power))]
    for j,(lo,hi) in enumerate(box):
        low,high=temp[j]
        first=2*j
        joint=max(lo*low,(power[first]-err)/scales[first],(power[first+1]-err)/scales[first+1])
        t=max(low,joint/hi)
        sunlight=joint/t
        need(lo<=sunlight<=hi and low<=t<=high,"attained shared thermal-light product")
        for i in (first,first+1):
            need(abs(scales[i]*sunlight*t-power[i])<=err,"verified physical-variable readout box")
            if j:
                need(1-step<=scales[i]/scales[i-2]<=1+step,"chronological scale bound")


def raw_inequality(label,group,floor):
    episode,rule,*terms=label.split("/")
    _,g,_,_,_,factors=group[episode]
    vector=[Q(0)]*6
    if rule=="support":
        j,=map(int,terms)
        vector[j]=-Q(1)
        return vector,Q(-1),g[j]-floor
    i,j=map(int,terms[:2])
    a=factors[i][j]
    vector[j//2]=-Q(1)
    if terms[-1]=="linear":
        vector[i//2]+=a
        return vector,-1-a,g[j//2]-a*g[i//2]
    need(terms[-1]=="floor","registered inequality branch")
    return vector,Q(-1),g[j//2]-a*floor


def match_dual(row,groups,floor,ceiling,support,cap,r):
    value=Q(0)
    coefficients=[Q(0)]*(len(support)+1)
    for name,u in row["dual"].items():
        multiplier=Q(u)
        need(multiplier>0,"positive saved dual multiplier")
        if name=="residual_nonnegative":
            value+=ceiling*multiplier
            coefficients[-1]+=multiplier
        elif name.startswith("bias_cap/"):
            axis=support.index(int(name.split("/")[1]))
            value+=multiplier*2*cap
            coefficients[axis]+=multiplier
        else:
            episode=name.split("/")[0]
            need(row["cohort"]=="joint" or groups[episode][0]=="august","no control leakage into training")
            raw,m,c=raw_inequality(name,groups,floor)
            effective=[raw[j] for j in support]
            value+=multiplier*(c+sum(effective)*cap-m*ceiling)
            coefficients=[a+multiplier*b for a,b in zip(coefficients,[*effective,-m],strict=True)]
    need(value==ceiling-r and min(coefficients[:-1],default=0)>=0 and coefficients[-1]>=1,
         "exact dual certifies the global minimum")


def audit(p,pin,report,upstream):
    records=observed(p,upstream)
    need(report["study"]==p["study"] and report["freeze_sha256"]==pin and
         report["episode_roles"]==[[name,role] for name,role,_ in records] and
         report["source_study"]==upstream[-1]["study"],"same bound input report")
    expected={(mode,Q(cap),s,cohort) for mode,cap,cohort in
              product(p["thermal_arms"],p["common_clock_bias_caps_W_m2"],p["fit_cohorts"])
              for s in (p["supports"] if Q(cap) else ["zero"])}
    r0=Q(p["residual_reference_W_m2"])
    ceiling=Q(p["constructive_residual_ceiling_W_m2"])
    cache={tag:constraint_bundle(upstream[0],tag,records) for tag in p["thermal_arms"]}
    stats=Counter()
    for row in report["results"]:
        mode,cap,shape,cohort=(row["thermal_arm"],Q(row["cap_W_m2"]),row["support_name"],row["cohort"])
        expected.remove((mode,cap,shape,cohort))
        groups,err,step,floor=cache[mode]
        support=p["supports"][shape] if cap else []
        x=list(map(Q,row["profile_W_m2"]))
        r=Q(row["minimum_residual_W_m2"])
        need(row["support"]==support and len(x)==6 and 0<=r<=ceiling and
             all(abs(v)<=cap if i in support else v==0 for i,v in enumerate(x)) and
             0<=row["cuts"]<p["maximum_constraint_rounds"],"declared physical-coordinate box")
        match_dual(row,groups,floor,ceiling,support,cap,r)
        attained,reference=({"august":[],"june":[]} for _ in range(2))
        for name,(month,g,_,_,_,factors) in groups.items():
            needed=min_for_episode(g,x,factors,floor)
            if needed<=r:
                attained[month].append(name)
                feasible_assignment(groups[name],x,r,err,step,floor)
                stats["constructive_episode_witnesses"]+=1
            if needed<=r0:
                reference[month].append(name)
            stats["episode_bounds_checked"]+=1
        need(attained==row["covered_at_minimum"] and reference==row["covered_at_registered_residual"] and
             len(attained["august"])==18 and (cohort!="joint" or len(attained["june"])==30),"exact transfer and fit coverage")
        if not cap:
            old=[v["arms"][mode]["samplewise_halfwidth"]["interval"][0] for v in upstream[-1]["episodes"]
                 if cohort=="joint" or v["cohort"]=="discovery"]
            need(r==max(Q(v) if v is not None else Q(0) for v in old),"exact no-bias parity")
        stats["certified_optima"]+=1
        stats["dual_support_rows"]+=len(row["dual"])
    need(not expected and stats["certified_optima"]==40,"complete fit roster")
    return {"status":"PASS","source_rows":upstream[0]["source_rows"],"counts":stats}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    args=cli.parse_args()
    p=read(HERE/"protocol.json")
    pin=args.freeze_sha256
    pinned(p,pin)
    need(digest(OUT)==args.study_sha256 and ATTEMPT.read_bytes()==encode(marker(pin)),
         "study and first attempt pins")
    result=audit(p,pin,read(OUT),lineage(p))
    print(encode(result|{"study_sha256":args.study_sha256}).decode(),end="")


if __name__=="__main__":
    main()
