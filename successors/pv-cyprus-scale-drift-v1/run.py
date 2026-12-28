"""Capture the exact DC-scale comparison on the pinned Cyprus archive."""

import argparse
from collections import Counter, defaultdict
import csv
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from typing import NamedTuple

from scale import critical_drift, daily_box, meaning, scale_ratio, supported


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
THERMAL = HERE.with_name("pv-cyprus-transfer-v1")
RESIDUAL_RECEIPT = "docs/results/2026/11-26/pv-cyprus-dc-residual-verification.json"
THERMAL_RECEIPT = "docs/results/2026/11-25/pv-cyprus-transfer-verification.json"
METHODS = ("README.md","protocol.json","run.py","scale.py","audit.py","tests/test_scale.py")


class Row(NamedTuple):
    source_row: int
    label: str
    irradiance: Q
    wind: Q
    ambient: Q
    temp: Q
    reasons: tuple


def need(ok, why):
    if not ok:
        raise ValueError(why)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def encode(report):
    return (json.dumps(report,default=str,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def checked(path,pin):
    need(digest(path)==pin,f"unchanged source file {path.name}")
    return read(path)


def bind(plan):
    residual = checked(OWNER/RESIDUAL_RECEIPT,plan["residual_receipt_sha256"])
    thermal = checked(OWNER/THERMAL_RECEIPT,plan["thermal_receipt_sha256"])
    need(residual["status"] == thermal["status"] == "PASS"
         and residual["source"]["doi"] == thermal["source"]["doi"]
         and thermal["source"]["license"] == "CC BY 4.0","accepted source and cohort")
    for r,key in ((residual,"files_sha256"),(thermal,"artifacts_sha256")):
        for path,pin in r[key].items():
            need(digest(OWNER/path)==pin,f"unchanged source artifact {path}")
    manifest = checked(THERMAL/"freeze.json", thermal["freeze_sha256"])
    for path,pin in manifest["files_sha256"].items():
        need(digest(THERMAL/path)==pin,f"unchanged source method {path}")
    dc = checked(HERE.with_name("pv-cyprus-dc-v1")/"protocol.json",plan["dc_protocol_sha256"])
    transfer = read(THERMAL/"protocol.json")
    source = read(THERMAL/"acquisition.json")
    tape = THERMAL/source["raw_path"]
    need(digest(tape)==residual["source"]["publisher_csv_sha256"]==source["raw_sha256"],
         "exact publisher trace")
    return transfer,dc,residual,read(THERMAL/"results/study.json"),tape


def samples(bound):
    transfer,dc,residual,prior,tape = bound
    spec = importlib.util.spec_from_file_location("cyprus_observation_admission",THERMAL/"run.py")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0,str(THERMAL))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    path,header = module.bind_body()
    need(path==tape,"same declared CSV")
    rows,flags = module.source_rows(path,header,transfer,Row)
    links,dispositions = module.day_links(rows,transfer["source_seconds"])
    need(len(rows)==prior["literal_rows"] and flags==prior["row_flags"] and dispositions==prior["link_dispositions"],
         "same raw cohort and dispositions")
    valid = [(left,right) for left,right in links if left.label[:7] in dc["test_months"]
             and left.irradiance>=dc["minimum_origin_Gpoa_W_m2"]]
    need(Counter(l.label[:7] for l,_ in valid)==residual["primary"]["evaluation_links"],"same daylight test links")
    need(len(valid)>0,"nonempty selected cohort")
    readings = []
    with tape.open(newline="",encoding="utf-8-sig") as handle:
        for entry in csv.DictReader(handle,strict=True):
            p,v,i = (Q(entry[field]) for field in ("Pdc","Vdc","Idc"))
            need(min(p,v,i)>=0,"nonnegative archived electrical channels")
            readings.append((p,v*i))
    need(len(readings)==len(rows),"same weather and electrical sample identities")
    return valid,readings


def setup(plan, bound):
    _,dc,_,_,_ = bound
    h = plan["sensitivity_halfwidths"]
    widths = tuple(Q(h[x]) for x in ("power_W","poa_W_m2","temperature_K"))
    fixed = Q(dc["primary_temperature_coefficient_per_K"])
    interval = tuple(map(Q,plan["temperature_coefficient_interval_per_K"]))
    need(all(x>0 for x in widths) and interval[0]<=fixed<=interval[1], "valid sensor and coefficient ranges")
    return widths,fixed,interval


def pair(plan, admitted, left, right, readings, daily):
    widths, fixed, interval = admitted
    roles = tuple(plan["channels"])
    lp = readings[left.source_row]
    rp = readings[right.source_row]
    endpoints = tuple(((x,left.irradiance,left.temp),(y,right.irradiance,right.temp))
                      for x,y in zip(lp,rp,strict=True))
    need(len(endpoints)==len(roles),"matched power channels")
    day = left.label[:10]
    out = {"source_rows":[left.source_row,right.source_row],"day":day,
           "ramp": "large" if abs(right.irradiance-left.irradiance)>=Q(plan["measured_irradiance_ramp_W_m2"])
                   else "small"}
    refusals = [tag for tag,(a,b) in zip(roles,endpoints,strict=True) if not supported(a,b,widths,interval)]
    if refusals:
        return out|{"unsupported_channels":refusals}
    channels = {}
    threshold = Q(plan["relative_change_threshold"])
    for tag,(a,b) in zip(roles,endpoints,strict=True):
        def ratio(r):
            return scale_ratio(a,b,widths,r,(fixed,))
        band = {name:ratio(Q(drift)) for name,drift in plan["drift_arms"].items()}
        record = {"bounds":band|{"independent_gamma_interval":scale_ratio(a,b,widths,Q(1),interval)},
                  "critical_drift_ticks":critical_drift(band["shared"],band["independent"],ratio,
                                                        plan["critical_drift_ticks_per_unit"])}
        record["directions"] = {name:meaning(values,threshold) for name,values in record["bounds"].items()}
        channels[tag] = record
        daily[day,tag][left.source_row] = daily_box(a,widths,interval)
        daily[day,tag][right.source_row] = daily_box(b,widths,interval)
    return out|{"channels":channels}


def summary(plan, rows, days):
    summary = defaultdict(Counter)
    for item in rows:
        for partition in ("all",item["day"][:7],item["ramp"]):
            summary[partition]["scheduled"] += 1
            if "unsupported_channels" in item:
                summary[partition]["unsupported"] += 1
                continue
            for key,channel in item["channels"].items():
                for name,sign in channel["directions"].items():
                    summary[partition][f"{key}/{name}/{sign}"] += 1
                critical = channel["critical_drift_ticks"]
                label = "still_incompatible" if critical is None else "shared_compatible" if critical==[0,0] else "resolved_with_drift"
                summary[partition][f"{key}/{label}"] += 1
            a,b = (item["channels"][k]["directions"]["independent"] for k in plan["channels"])
            summary[partition]["both_channels_confirm_same_direction"] += a==b!="unresolved"
    daily = {}
    for tag in plan["channels"]:
        rows = [row for row in days if row["channel"]==tag]
        daily[tag] = {"days":len(rows),"no_common_scale":sum(Q(row["minimum_span_ratio"])>1 for row in rows),
                      "forced_span_above_5_percent":sum(Q(row["minimum_span_ratio"])>1+Q(plan["relative_change_threshold"]) for row in rows)}
    return {"link_partitions":summary,"daily":daily}


def compute(plan,bound,pin):
    daily = defaultdict(dict)
    valid,readings = samples(bound)
    admission = setup(plan,bound)
    rows = [pair(plan,admission,left,right,readings,daily) for left,right in valid]
    days = []
    for (day,tag),nodes in sorted(daily.items()):
        l = max(nodes,key=lambda i:(nodes[i][0],i))
        u = min(nodes,key=lambda i:(nodes[i][1],i))
        days.append({"day":day,"channel":tag,"nodes":len(nodes),"witness_rows":[l,u],
                     "minimum_span_ratio":max(Q(1),nodes[l][0]/nodes[u][1])})
    return {"study":plan["study"],"freeze_sha256":pin,"rows":rows,"days":days,"summary":summary(plan,rows,days)}


def manifest(plan):
    return {"study":plan["study"],"before_first_scale_drift_outcomes":True,
            "files_sha256":{name:digest(HERE/name) for name in METHODS}}


def verify(plan,pin):
    path = HERE/"freeze.json"
    need(digest(path)==pin and read(path)==manifest(plan),"external pin and unchanged method")


def marker(plan,pin):
    return encode({"exclusive":True,"study":plan["study"],"freeze_sha256":pin})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","capture","replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE/"protocol.json")
    bound = bind(plan)
    if args.action=="freeze":
        with (HERE/"freeze.json").open("xb") as stream:
            stream.write(encode(manifest(plan)))
        print(digest(HERE/"freeze.json"))
        return
    pin = args.freeze_sha256
    verify(plan,pin)
    target = HERE/"results"
    first = target/"first-attempt.json"
    result = target/"study.json"
    if args.action=="capture":
        target.mkdir()
        with first.open("xb") as stream:
            stream.write(marker(plan,pin))
        data = encode(compute(plan,bound,pin))
        with result.open("xb") as stream:
            stream.write(data)
    else:
        need(first.read_bytes()==marker(plan,pin),"unchanged first attempt marker")
        need(result.read_bytes()==encode(compute(plan,bound,pin)),"byte-identical scale drift replay")
    print(json.dumps({"status":"PASS","study_sha256":digest(result)}))


if __name__=="__main__":
    main()
