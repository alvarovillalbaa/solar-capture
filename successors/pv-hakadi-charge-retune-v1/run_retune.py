"""Certify retuned TalTech export and common stock for two Hakadi counts."""

import argparse
from fractions import Fraction as Q
from math import ceil
from pathlib import Path
import sys

from ramp_support import cyclic_maximum, stock_ticks

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
PRIOR = HERE.with_name("pv-hakadi-charge-join-v1")
RECEIPT = OWNER/"docs/results/2026/12-03/pv-hakadi-charge-join-verification.json"
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"

sys.path.insert(0,str(PRIOR))
import run_charge_join as join
from run_charge_join import claim, digest, encoded, load, need, restore
from run_standby import WH, prefix_bounds


def bind():
    plan = load(HERE/"protocol.json")
    need(plan["power_tick_mW"] == 1, "integer-milliwatt support coordinates")
    pin = plan["join_receipt_sha256"]
    proof = load(RECEIPT)
    need(digest(RECEIPT) == pin and proof["status"] == proof["independent_audit"]["status"] == "PASS"
         and proof["exact_replay"], "pinned charge-join proof")
    sources = proof["files_sha256_from_research_root"] | {str(RECEIPT.relative_to(ROOT)):pin}
    for path,expected in sources.items():
        src = ROOT/path
        need(src.is_relative_to(ROOT) and src.resolve() == src and digest(src) == expected, "confined pinned prior inputs")
    _,inputs,prior,proposals,_,method = join.bind()
    past = PRIOR/"results/study.json"
    need(load(PRIOR/"freeze.json") == method and digest(PRIOR/"freeze.json") == proof["freeze_sha256"]
         and digest(past) == proof["study_sha256"], "same measured charge limits and dispatched exports")
    names = ("protocol.json","README.md","ramp_support.py","run_retune.py","audit_retune.py","verify_export.py")
    freeze = {"study":plan["study"],"source_sha256":sources,"files_sha256":{n:digest(HERE/n) for n in names}}
    return plan,inputs,prior,proposals,load(past),freeze


def blend(supports, fraction):
    if len(supports) == 1:
        return supports[0]["export_mW"],1
    a,b = fraction.numerator,fraction.denominator
    left,right = [row["export_mW"] for row in supports]
    return [(b-a)*l+a*r for l,r in zip(left,right,strict=True)],b


def compute_stock(analysis, paths, key, charge, export, den):
    eta = analysis.eta
    lower = upper = drawdown = Q(0)
    steps = 0
    for case,(path,scale) in paths.items():
        if case == key:
            path = [stock_ticks(g*den,e,charge*den,eta) for g,e in zip(analysis.raw[key],export,strict=True)]
            scale = den*eta.denominator*WH
        else:
            ceiling = Q(charge)*eta*scale/WH
            path = [min(ceiling.numerator,x*ceiling.denominator) for x in path]
            scale *= ceiling.denominator
        (a,b,d,gain),_ = prefix_bounds(path)
        need(gain >= 0, "all retuned and retained runs close at the lower charge bound")
        lower = max(lower,Q(a,scale))
        upper = max(upper,Q(b,scale))
        drawdown = max(drawdown,Q(d,scale))
        steps += len(path)
    required = max(lower+upper,drawdown)
    return required,[lower,required-upper],steps


def cutoff_check(inputs, prior, count, capacity):
    screen = inputs[3]
    cases = []
    for row in screen["rows"]:
        if row["strings"] == count and row["rate_C"] == "2":
            work = list(map(Q,row["maximum_robust_AC_stock_Wh"]))
            cases.append({"grid_mV":row["grid_mV"],"extra_halfwidth_uV":row["extra_halfwidth_uV"],
                          "stock_lower_Wh":work[0],"verified_stock_margin_Wh":work[0]-capacity})
    need(bool(cases), "registered matched cutoff cases")
    return cases


def evaluate(plan, inputs, prior, proposals, before, marker):
    analysis,paths = restore(inputs,prior,proposals,literal=False)
    key = tuple(plan["reoptimize_run"])
    floor = analysis.energy[key][1]
    trace = analysis.raw[key]
    rows = []
    charges = {r["strings"]:Q(r["AC_upper_W_before_converter"])*1000 for r in before["comparison"]["ten_second_mean"]["prior_counts"]}
    for count in plan["string_counts"]:
        low,high = int(charges[count]),ceil(charges[count])
        failing = [tuple(row["run"]) for row in before["runs"] if Q(row["fixed_AC_minimum_W"])*1000 > low]
        need(failing == [key], "only the registered run needs energy reoptimization")
        outcomes = []
        for label,rating in (("lower",low),("upper",high)):
            price,supports,w,probes = cyclic_maximum(trace,rating,analysis.power,analysis.cap,analysis.ramp,
                                                      analysis.eta,plan["maximum_dual_probes"])
            export,den = blend(supports,w)
            margin = (Q(sum(export),den)-floor)/WH
            outcomes.append({"rounding":label,"charge_AC_mW":rating,"dual_weight":price,"supports":supports,
                             "right_mix_fraction":w,"probes":probes,"optimal_cycle_margin_Wh":margin})
            if label == "lower" and margin >= 0:
                required,opening,steps = compute_stock(analysis,paths,key,rating,export,den)
                outcomes[-1].update({"common_capacity_Wh":required,"opening_interval_Wh":opening,
                                     "native_stock_bins":steps,"cutoff_settings":cutoff_check(inputs,prior,count,required)})
        rows.append({"strings":count,"AC_ceiling_mW":charges[count],"outcomes":outcomes})
    return marker | {"reoptimized_case":key,"retained_runs":len(paths)-1,"counts":rows}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs,method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh Hakadi retune")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    need(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned ramp-retune method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first,study = OUT/"first-attempt.json",OUT/"study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first,marker)
        claim(study,evaluate(*inputs,marker))
        print(digest(study))
        return
    need(load(first) == marker and digest(study) == args.study_sha256, "pinned ramp-retune result")
    if args.action == "replay":
        need(study.read_bytes() == encoded(evaluate(*inputs,marker)), "byte-identical retuned schedule replay")
        print(args.study_sha256)
    else:
        from audit_retune import audit
        sys.stdout.buffer.write(encoded(audit(*inputs,load(study),marker)|{"study_sha256":args.study_sha256}))


if __name__ == "__main__":
    main()
