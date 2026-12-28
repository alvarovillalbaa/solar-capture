"""Preserve and verify the local-stock capacity interval at fixed converter power."""

import argparse
from collections import defaultdict
from fractions import Fraction as Q
from itertools import accumulate
from pathlib import Path
import sys

from local_stock import contrast_cut, envelope_cut, schedule


HERE = Path(__file__).resolve().parent
CONVERTER = HERE.with_name("pv-slew-converter-v1")
SLEW = HERE.with_name("pv-export-slew-v1")
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"
METHOD = ("README.md","protocol.json","local_stock.py","run_stock.py","tests/test_stock.py")

sys.path[:0] = [str(CONVERTER),str(SLEW)]
from audit_slew import cones, literal_days
from run_converter import admitted, bind as bind_converter, claim, days, digest, encoded, greatest, load, need, outcome, runs
del sys.path[:2]


def bind():
    protocol = load(HERE/"protocol.json")
    _, plan, ramp, source, compact, clipping, _, parent = bind_converter()
    pinned = admitted(parent, protocol["converter_freeze_sha256"])
    prior = outcome(pinned, protocol["converter_study_sha256"])
    audit_path = CONVERTER/"results/audit.json"
    need(digest(audit_path) == protocol["converter_audit_sha256"], "pinned minimum converter audit")
    audit = load(audit_path)
    case = prior["cases"][protocol["source_case"]]
    cap, rate, dt = map(int, protocol["source_case"].split("/"))
    step, remainder = divmod(rate*1000*dt,60)
    need(audit["status"] == "PASS" and audit["study_sha256"] == protocol["converter_study_sha256"]
         and dt == plan["native_seconds"] and remainder == 0
         and 2*protocol["guide_half_width_bins"]*step == cap*1000, "retained grid and exact reflective mean ramp")
    freeze = {"study": protocol["study"], "source_case": protocol["source_case"],
              "converter_study_sha256": protocol["converter_study_sha256"],
              "projection_sha256": digest(source), "files_sha256": {name:digest(HERE/name) for name in METHOD}}
    return protocol, ramp, source, compact, clipping, prior, case, cap*1000, step, freeze


def observed_runs(source, cap):
    for date, day in source:
        for start, values in runs(day):
            yield date, start, tuple(min(cap, a) for a in values)


def rescale_envelopes(a, cap, step, solver):
    _, q = solver(a, step)
    _, reflected = solver([cap-v for v in a], step)
    return q, [cap-v for v in reflected]


def stocks(rows):
    low = min(Q(row["relative_stock_Wh"][0]) for row in rows)
    high = max(Q(row["relative_stock_Wh"][1]) for row in rows)
    lower = lambda row: max(Q(row["converter_interval_lower_Wh"]),Q(row["paired_window_lower_Wh"]))
    biggest = max(rows, key=lower)
    return {"common_initial_stock_Wh": -low, "common_capacity_upper_Wh": high-low,
            "common_capacity_lower_Wh": lower(biggest),
            "largest_lower_bound_run": [biggest["date"],biggest["start_quarter"]],
            "max_window_bound_Wh": max(Q(row["paired_window_lower_Wh"]) for row in rows),
            "max_converter_bound_Wh": max(Q(row["converter_interval_lower_Wh"]) for row in rows)}


def verify_support(rows, prior, case, protocol):
    original = {(r["date"],r["start_quarter"]):r["bins"] for r in prior["rows"] if r["case"]==protocol["source_case"]}
    support = {(r["date"],r["start_quarter"]):r["bins"] for r in rows}
    need(len(support) == len(rows) == len(original) and support == original, "identical ordered native run support")
    need(Q(sum(r["source_mW_bins"] for r in rows),360000) == Q(case["cap_only_Wh"]),
         "same complete cap-only export under terminal closure")


def compute(protocol, observed, prior, case, cap, step, marker):
    power = 1000*Q(case["common_min_converter_W"])
    rows = []
    for date, start, a in observed:
        q,p = rescale_envelopes(a, cap, step, greatest)
        capacity, window = contrast_cut(a, step, cap)
        shift, extrema = schedule(a,q,p,cap,power,protocol["guide_half_width_bins"])
        rows.append({"date":date,"start_quarter":start,"bins":len(a),"source_mW_bins":sum(a),
                     "relative_stock_Wh":extrema,"guide_shift_scaled":shift,
                     "converter_interval_lower_Wh":envelope_cut(a,q,p,cap,power),
                     "paired_window_lower_Wh":capacity,"window_mid_index_and_length":window})
    verify_support(rows, prior, case, protocol)
    return {"status":"PASS",**marker,"converter_W":case["common_min_converter_W"],
            "cap_only_Wh":case["cap_only_Wh"], "rows":rows,"summary":stocks(rows)}


def inspect_path(a, q, p, row, cap, step, power, half):
    kernel = 4*half
    shift = Q(row["guide_shift_scaled"])
    scale = kernel*power.denominator*shift.denominator
    b = int(power*scale)
    delta = shift.numerator
    prefix = list(accumulate(a, initial=0))
    n = len(a)
    last = None
    net = low = high = 0
    excess = deficit = min_excess = min_deficit = lower_cut = 0
    for index,(obs,q_i,p_i) in enumerate(zip(a,q,p,strict=True)):
        left, right = index-half,index+half
        points = prefix[min(n,right+1)]-prefix[max(0,left)]
        if left<0:
            points += prefix[-left]
        if right>=n:
            points += prefix[n]-prefix[2*n-right-1]
        a_left = a[left] if left>=0 else a[-left-1]
        a_right = a[right] if right<n else a[2*n-right-1]
        weighted = 2*points-a_left-a_right
        l,u = max(0,p_i*scale-b),min(cap*scale,q_i*scale+b)
        level = min(u,max(l,weighted*(scale//kernel)+delta))
        need(l<=u and 0<=level<=cap*scale and abs(level-obs*scale)<=b
             and (last is None or abs(level-last)<=step*scale), "local feasible cap, converter and ramp")
        last = level
        net += obs*scale-level
        low,high = min(low,net),max(high,net)
        excess += obs*scale-u
        deficit += l-obs*scale
        lower_cut = max(lower_cut,excess-min_excess,deficit-min_deficit)
        min_excess,min_deficit = min(min_excess,excess),min(min_deficit,deficit)
    need(net==0 and [Q(low,360000*scale),Q(high,360000*scale)] == list(map(Q,row["relative_stock_Wh"])) and
         Q(lower_cut,360000*scale)==Q(row["converter_interval_lower_Wh"]), "independent exact closing stocks and converter bound")
    window = row["window_mid_index_and_length"]
    if window:
        middle,length = window
        need(0<length and length<=middle<=n-length, "valid adjacent observation slices")
        gap = abs(sum(a[middle:middle+length])-sum(a[middle-length:middle]))
        need(gap>step*length**2 and Q(gap-step*length**2,720000)==Q(row["paired_window_lower_Wh"]),
             "independent necessary window cut")
    else:
        need(Q(row["paired_window_lower_Wh"])==0, "nonnegative trivial lower cut")


def audit(protocol, observed, prior, case, cap, step, result, marker):
    need(result["status"]=="PASS" and all(result[k]==v for k,v in marker.items()) and
         Q(result["converter_W"])==Q(case["common_min_converter_W"]) and
         Q(result["cap_only_Wh"])==Q(case["cap_only_Wh"]), "same common converter and export target")
    power = Q(case["common_min_converter_W"])*1000
    verify_support(result["rows"],prior,case,protocol)
    ledger = defaultdict(int)
    for (date,start,a),row in zip(observed,result["rows"],strict=True):
        need((date,start,len(a),sum(a))==(row["date"],row["start_quarter"],row["bins"],row["source_mW_bins"]),
             "independently decoded source")
        q,p = rescale_envelopes(a,cap,step,cones)
        inspect_path(a,q,p,row,cap,step,power,protocol["guide_half_width_bins"])
        ledger["paths_checked"] += 1
        ledger["stock_and_ramp_positions_checked"] += len(a)
        ledger["paired_window_witnesses_checked"] += row["window_mid_index_and_length"] is not None
    need(encoded(stocks(result["rows"]))==encoded(result["summary"]), "reconciled common stock summary")
    return {"status":"PASS",**ledger}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    protocol,ramp,source,compact,clipping,prior,case,cap,step,freeze = bind()
    if args.mode=="seal":
        need(not OUT.exists(),"fresh local stock successor")
        claim(FREEZE,freeze)
        print(digest(FREEZE))
        return
    pin = args.freeze_sha256
    need(digest(FREEZE)==pin and load(FREEZE)==freeze,"externally pinned local stock method")
    marker = {"study":freeze["study"],"freeze_sha256":pin,"exclusive_first_capture":True}
    path = OUT/"study.json"
    if args.mode=="capture":
        OUT.mkdir()
        claim(OUT/"first-attempt.json",marker)
    else:
        need(load(OUT/"first-attempt.json")==marker and digest(path)==args.study_sha256,
             "externally pinned local stock outcome")
    if args.mode=="audit":
        observed = observed_runs(literal_days(source,compact,clipping),cap)
        report = audit(protocol,observed,prior,case,cap,step,load(path),marker)
        print(encoded(report|{"study_sha256":args.study_sha256}).decode(),end="")
        return
    observed = observed_runs(days(ramp,compact,clipping),cap)
    result = compute(protocol,observed,prior,case,cap,step,marker)
    if args.mode=="capture":
        claim(path,result)
    else:
        need(path.read_bytes()==encoded(result),"byte-identical local stock replay")
    print(digest(path))


if __name__=="__main__":
    main()
