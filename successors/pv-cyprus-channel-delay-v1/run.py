"""Freeze, calibrate and replay the Cyprus common channel-offset comparison."""

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from typing import NamedTuple

from lag import common, compatibility, score, simultaneous


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PRIOR = HERE.with_name("pv-cyprus-scale-drift-v1")
PRIOR_RECEIPT = "docs/results/2026/11-26/pv-cyprus-scale-drift-verification.json"
METHOD = ("README.md","protocol.json","run.py","lag.py","audit.py","tests/test_lag.py")


class Node(NamedTuple):
    stamp: datetime
    irradiance: Q
    temperature: Q
    powers: tuple
    eligible: bool


def need(ok, label):
    if not ok:
        raise ValueError(label)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def encode(value):
    return (json.dumps(value,default=str,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def load_module(name, folder):
    spec = importlib.util.spec_from_file_location(name,folder/"run.py")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0,str(folder))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


def bind(plan):
    receipt = OWNER/PRIOR_RECEIPT
    need(digest(receipt)==plan["parent_receipt_sha256"],"unchanged scale drift receipt")
    earlier = read(receipt)
    need(earlier["status"]=="PASS","accepted measured archive")
    for p,pin in earlier["files_sha256"].items():
        need(digest(OWNER/p)==pin,f"unchanged predecessor artifact {p}")
    for p,pin in read(PRIOR/"freeze.json")["files_sha256"].items():
        need(digest(PRIOR/p)==pin,f"unchanged predecessor method {p}")
    module = load_module("scale_drift_owner",PRIOR)
    parent_plan = read(PRIOR/"protocol.json")
    source = module.bind(parent_plan)
    discovery = read(PRIOR/"results/linear-light.json")
    need(len(discovery["both_channels"])==
         earlier["primary"]["independent_offsets_and_broader_gamma_both_channels"]["increases"],
         "same published discoveries")
    widths,gamma,coefficients = module.setup(parent_plan,source)
    return source,discovery,widths,gamma,coefficients,Q(parent_plan["relative_change_threshold"])


def nodes(bound):
    (weather,_,_,thermal,source), *_ = bound
    owner = load_module("thermal_source_admission",HERE.with_name("pv-cyprus-transfer-v1"))
    path,header = owner.bind_body()
    need(path==source,"same archival CSV")
    raw, flags = owner.source_rows(path,header,weather,
        NamedTuple("SourceRow", (("source_row",int),("label",str),("g",Q),("wind",Q),
                                 ("air",Q),("t",Q),("reasons",tuple))))
    need(len(raw)==thermal["literal_rows"] and flags==thermal["row_flags"],"whole frozen cohort")
    values = []
    with path.open(encoding="utf-8-sig",newline="") as stream:
        reader = csv.DictReader(stream,strict=True)
        for entry,p in zip(reader,raw,strict=True):
            power,voltage,current = (Q(entry[k]) for k in ("Pdc","Vdc","Idc"))
            values.append(Node(datetime.fromisoformat(p.label),p.g,p.t,(power,voltage*current),not p.reasons))
    return values


def context(samples, index, period, widths):
    if not 2<=index<len(samples)-1:
        return "missing_shift_neighbor"
    four = samples[index-2:index+2]
    if any(p.stamp.date()!=four[0].stamp.date() for p in four):
        return "cross_day_shift"
    if any((b.stamp-a.stamp).total_seconds()!=period for a,b in zip(four,four[1:])):
        return "shift_gap"
    if any(not n.eligible for n in four):
        return "ineligible_shift_neighbor"
    if min(n.irradiance for n in four)<=widths[1]:
        return "irradiance_support"
    a,b = four[1:3]
    if min((*a.powers,*b.powers))<=widths[0]:
        return "power_support"
    return tuple(n.irradiance for n in four),(a.temperature,b.temperature),(a.powers,b.powers)


def matrix(values, plan, widths, period, origin_limit):
    monthly = defaultdict(list)
    for i,(a,b) in enumerate(zip(values,values[1:]),start=1):
        if ((b.stamp-a.stamp).total_seconds()==period and a.stamp.date()==b.stamp.date()
                and a.eligible and b.eligible and a.irradiance>=origin_limit):
            monthly[b.stamp.strftime("%Y-%m")].append((i,context(values,i,period,widths)))
    expected = {plan["calibration_month"],*plan["discovery_months"],*plan["evaluation_months"]}
    need(set(monthly)==expected,"complete month roles")
    return monthly


def by_month(rows, plan, period, gamma):
    accepted = [(i,value) for i,value in rows if not isinstance(value,str)]
    need(bool(accepted),"nonempty matched month")
    arms = {}
    scale = plan["relative_error_ticks_per_unit"]
    for seconds in plan["shift_seconds"]:
        values = sorted(tick for _,row in accepted for tick in score(*row,seconds,period,gamma,scale))
        arms[seconds] = {"sum_ticks":sum(values),"count":len(values),
                         "p95_ticks":values[(95*len(values)+99)//100-1]}
    return {"scheduled":len(rows),"matched":len(accepted),
            "refusals":Counter(v for _,v in rows if isinstance(v,str)),
            "matched_ending_rows_sha256":sha256(encode([i for i,_ in accepted])).hexdigest(),"arms":arms}


def calendar_diagnostic(samples, plan, bound, period):
    _, discovery, widths, _, coefficients, margin = bound
    original = [p["rows"][1] for p in discovery["both_channels"]]
    need(all(p["rows"][0]+1==p["rows"][1] and p["direction"]=="increase" and p["same_direction_with_legacy"]
             for p in discovery["both_channels"]),"unchanged electrical discoveries")
    output = {}
    for kind,offsets in (("origins",[0]),("surrounding",plan["around_discovery_ending_label_offsets_s"])):
        rows, sets = [], []
        for end in original:
            for offset in offsets:
                index = end+offset//period
                data = context(samples,index,period,widths)
                row = {"source_rows":[index-1,index],"ending_label":samples[index].stamp.isoformat(),
                       "relative_to_discovery_s":offset}
                if isinstance(data,str):
                    rows.append(row|{"refusal":data})
                    continue
                result = compatibility(*data,widths,coefficients,margin,period)
                rows.append(row|{"compatible_seconds":result})
                sets.append(result)
        best,witness = simultaneous(sets,period)
        output[kind] = {"scheduled":len(rows),"supported":len(sets),"rows":rows,
                        "common_seconds":common(sets,period),"maximum_simultaneous":best,
                        "one_maximizing_offset_s":witness}
    return output


def manifest(plan):
    return {"study":plan["study"],"before_first_time_alignment_outcome":True,
            "files_sha256":{p:digest(HERE/p) for p in METHOD}}


def verify(plan,pin):
    need(digest(HERE/"freeze.json")==pin and read(HERE/"freeze.json")==manifest(plan),"external pin and unchanged method")


def marker(plan,pin):
    return {"study":plan["study"],"exclusive":True,"freeze_sha256":pin}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","capture","replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE/"protocol.json")
    base = bind(plan)

    def retain(path,record):
        body = encode(record)
        if args.action=="replay":
            need(path.read_bytes()==body,f"byte-identical {path.name}")
        else:
            with path.open("xb") as f:
                f.write(body)
        return sha256(body).hexdigest()

    if args.action=="freeze":
        print(retain(HERE/"freeze.json",manifest(plan)))
        return
    pin = args.freeze_sha256
    verify(plan,pin)
    target = HERE/"results"
    if args.action=="capture":
        target.mkdir()
    retain(target/"first-attempt.json",marker(plan,pin))
    (weather,dc,*_), _, widths, gamma, _, _ = base
    values = nodes(base)
    period = weather["source_seconds"]
    need(min(plan["shift_seconds"])==-period and max(plan["shift_seconds"])==period,"fixed shift support")
    rows = matrix(values,plan,widths,period,dc["minimum_origin_Gpoa_W_m2"])
    june = by_month(rows[plan["calibration_month"]],plan,period,gamma)
    selected = min(june["arms"],key=lambda s:(june["arms"][s]["sum_ticks"],abs(s),s))
    calibration = retain(target/"calibration.json",{"freeze_sha256":pin,"month":plan["calibration_month"],
                         "selected_offset_s":selected,"scores":june})
    others = {month:by_month(rows[month],plan,period,gamma) for month in
              (*plan["discovery_months"],*plan["evaluation_months"])}
    all_better = all(others[m]["arms"][selected]["sum_ticks"]<others[m]["arms"][0]["sum_ticks"]
                     for m in plan["evaluation_months"])
    result = retain(target/"study.json",{"study":plan["study"],"freeze_sha256":pin,"calibration_sha256":calibration,
        "selected_offset_s":selected,"months":others,"strictly_improved_in_every_evaluation_month":all_better,
        "discovery":calendar_diagnostic(values,plan,base,period)})
    print(json.dumps({"status":"PASS","study_sha256":result}))


if __name__=="__main__":
    main()
