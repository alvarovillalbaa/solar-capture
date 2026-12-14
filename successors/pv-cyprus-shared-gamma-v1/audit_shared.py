"""Verify shared-gamma residual bounds without running the LP search."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from itertools import pairwise
import sys

from run_shared import ATTEMPT,HERE,OUT,PARENT,bind,digest,encode,marker,need,pinned,read

sys.path.insert(0,str(PARENT))
from audit_profile import constraint_bundle,feasible_assignment,match_dual,min_for_episode,observed
sys.path.pop(0)


def audit(p,pin,result,anchor):
    parent,source,old=anchor
    groups=observed(parent,source)
    lo,hi=map(Q,p["gamma_range_per_K"])
    cap=Q(p["bias_cap_W_m2"])
    ceiling=Q(parent["constructive_residual_ceiling_W_m2"])
    reference=Q(p["target_residual_W_m2"])
    need(result["study"]==p["study"] and result["freeze_sha256"]==pin and
         result["episode_count"]==len(groups)==48,"frozen cohort and shared model")
    stats=Counter()

    def verify_fit(record,gamma):
        spec=source[0] | {"gamma_arms_per_K":{"gamma":gamma}}
        policies,dp,step,floor=constraint_bundle(spec,"gamma",groups)
        config=list(map(Q,record["profile_W_m2"]))
        r=Q(record["minimum_residual_W_m2"])
        need(record["cohort"]=="joint" and record["support"]==list(range(6)) and Q(record["cap_W_m2"])==cap
             and len(config)==6 and all(abs(x)<=cap for x in config) and 0<=r<=ceiling,
             "same registered clock profile box")
        match_dual(record,policies,floor,ceiling,list(range(6)),cap,r)
        covered={"august":[],"june":[]}
        at_reference={"august":[],"june":[]}
        for name,card in policies.items():
            month,lights,_,_,_,factors=card
            need(min_for_episode(lights,config,factors,floor)<=r,"attained sensitivity cap in every episode")
            feasible_assignment(card,config,r,dp,step,floor)
            covered[month].append(name)
            if min_for_episode(lights,config,factors,floor)<=reference:
                at_reference[month].append(name)
            stats["reconstructed_episode_roles"]+=1
        need(covered==record["covered_at_minimum"] and
             at_reference==record["covered_at_registered_residual"],"verified control and training coverage")
        stats["optimum_duals"]+=1
        return r

    cover=result["closed_gamma_cover"]
    spans=[tuple(map(Q,row["interval_per_K"])) for row in cover]
    need(0<len(spans)<=1+p["maximum_bisections"] and spans[0][0]==lo and spans[-1][1]==hi and
         all(a<b for a,b in spans) and all(b==a for (_,b),(a,_) in pairwise(spans)),
         "full continuous coefficient cover")
    lower=[]
    for (a,b),row in zip(spans,cover,strict=True):
        d=row["depth"]
        parts=2**d
        need(type(d) is int and 0<=d<=p["maximum_depth"] and (b-a)*parts==hi-lo and
             ((a-lo)*parts/(hi-lo)).denominator==1,"registered dyadic leaf")
        lower.append(verify_fit(row["relaxed_fit"],[a,b]))
    fixed=result["fixed_gamma_fits"]
    roster=[Q(row["gamma_per_K"]) for row in fixed]
    need(roster==sorted({x for a,b in spans for x in (a,b,(a+b)/2)}),
         "all sampled coefficient endpoints and centers")
    upper=[(verify_fit(row["fit"],[q]),q) for row,q in zip(fixed,roster,strict=True)]
    found,best=min(upper)
    smallest=min(lower)
    status="target_excluded" if smallest>reference else ("target_compatible" if found<=reference else "unresolved")
    need(list(map(Q,result["residual_bracket_W_m2"]))==[smallest,found] and result["status"]==status and
         smallest<=found and Q(result["best_evaluated_gamma_per_K"])==best,"certified continuous minimum bracket")
    parent_row=next(c for c in old["results"] if c["thermal_arm"]=="samplewise" and
                    c["support_name"]=="all_labels" and c["cohort"]=="joint" and Q(c["cap_W_m2"])==cap)
    need(Q(result["root_samplewise_minimum_W_m2"])==Q(parent_row["minimum_residual_W_m2"]),
         "preserved independent-thermal parent result")
    return {"status":"PASS","closed_coefficient_leaves":len(spans),"fixed_coefficient_roles":len(roster),
            "counts":stats,"decision":status}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    args=cli.parse_args()
    p=read(HERE/"protocol.json")
    pin=args.freeze_sha256
    pinned(p,pin)
    need(digest(OUT)==args.study_sha256 and ATTEMPT.read_bytes()==encode(marker(pin)),
         "coefficient study and exclusive first attempt")
    c=audit(p,pin,read(OUT),bind(p))
    print(encode(c|{"study_sha256":args.study_sha256}).decode(),end="")


if __name__=="__main__":
    main()
