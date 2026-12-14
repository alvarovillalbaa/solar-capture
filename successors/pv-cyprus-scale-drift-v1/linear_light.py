"""Exploratory sensitivity frozen after the main result and before switching the light response.

Recompute the independent-offset, broad-temperature-coefficient comparison
on identical links, with a linear irradiance multiplier throughout. Retain
all directions and the source rows where both channels confirm a change.
"""

import argparse
from collections import Counter
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

from audit import read_cohort
from run import HERE, bind, digest, encode, need, read, verify


MAIN_PIN = "8e1b4f6cc768481d08cbdc6f0181aa15e49751fd35ab611b6dfaf71819c25fed"
OUTCOME_PIN = "58068c797ad6cff452a01ba761281ad7d7027850447267a677e3b8707c433efb"


def compare(plan, pin):
    verify(plan, MAIN_PIN)
    path = HERE/"results/study.json"
    need(digest(path)==OUTCOME_PIN,"unchanged main input")
    main = read(path)
    axes = plan["sensitivity_halfwidths"]
    w,g,t = (Q(axes[name]) for name in ("power_W","poa_W_m2","temperature_K"))
    gamma = tuple(map(Q,plan["temperature_coefficient_interval_per_K"]))
    m = Q(plan["relative_change_threshold"])
    count = Counter()
    jointly = []
    for (a,b),initial in zip(read_cohort(bind(plan)),main["rows"],strict=True):
        need(initial["source_rows"]==[a[0],b[0]],"same exploratory cohort")
        if "unsupported_channels" in initial:
            count["unsupported"] += 1
            continue
        g0,t0 = a[3]
        g1,t1 = b[3]
        temperature = [(1+c*(t0+x-25))/(1+c*(t1+y-25)) for c,x,y in product(gamma,(-t,t),(-t,t))]
        signs = []
        for index,channel in enumerate(plan["channels"]):
            p0,p1 = a[4][index],b[4][index]
            low = (p1-w)*(g0-g)*min(temperature)/((p0+w)*(g1+g))
            high = (p1+w)*(g0+g)*max(temperature)/((p0-w)*(g1-g))
            sign = "increase" if low>1+m else "decrease" if high<1-m else "unresolved"
            count[f"{channel}/{sign}"] += 1
            signs.append(sign)
        if signs[0]==signs[1]!="unresolved":
            jointly.append({"rows":[a[0],b[0]],"ending_label":b[1].isoformat(),"direction":signs[0],
                            "same_direction_with_legacy": all(initial["channels"][channel]["directions"]
                                ["independent_gamma_interval"]==signs[0] for channel in plan["channels"])})
    return {"study":plan["study"],"stage":"retrospective linear-light sensitivity",
            "exploratory_method_sha256":pin,"main_outcome_sha256":OUTCOME_PIN,
            "scheduled_links":len(main["rows"]),"counts":count,"both_channels":jointly}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("capture","replay"))
    parser.add_argument("--method-sha256",required=True)
    args = parser.parse_args()
    need(digest(Path(__file__))==args.method_sha256,"unchanged exploratory method pin")
    result = HERE/"results/linear-light.json"
    encoded = encode(compare(read(HERE/"protocol.json"),args.method_sha256))
    if args.action=="capture":
        with result.open("xb") as body:
            body.write(encoded)
    else:
        need(result.read_bytes()==encoded,"byte-identical linear-light study")
    print(json.dumps({"status":"PASS","study_sha256":digest(result)}))
