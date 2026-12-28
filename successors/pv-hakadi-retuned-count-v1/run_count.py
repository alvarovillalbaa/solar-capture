"""Locate the first charge-admissible string count with the June 22 retune."""

import argparse
from fractions import Fraction as Q
from math import ceil
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
PRIOR = HERE.with_name("pv-hakadi-charge-retune-v1")
RECEIPT = OWNER/"docs/results/2026/12-03/pv-hakadi-charge-retune-verification.json"
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"

sys.path.insert(0,str(PRIOR))
import run_retune as parent
from run_retune import WH, blend, claim, compute_stock, cyclic_maximum, digest, encoded, load, need, restore


def bind():
    plan = load(HERE/"protocol.json")
    pin = plan["prior_retune_receipt_sha256"]
    proof = load(RECEIPT)
    need(digest(RECEIPT) == pin and proof["status"] == proof["independent_audit"]["status"] == "PASS"
         and proof["exact_replay"], "pinned exact 55 and 56 string exclusions")
    sources = proof["files_sha256_from_research_root"] | {str(RECEIPT.relative_to(ROOT)):pin}
    for path,expected in sources.items():
        src = ROOT/path
        need(src.is_relative_to(ROOT) and src.resolve() == src and digest(src) == expected, "confined pinned prior inputs")
    _,inputs,prior,proposals,charge,method = parent.bind()
    past = PRIOR/"results/study.json"
    need(load(PRIOR/"freeze.json") == method and digest(PRIOR/"freeze.json") == proof["freeze_sha256"]
         and digest(past) == proof["study_sha256"], "same prior charge retune")
    names = ("protocol.json","README.md","run_count.py","audit_count.py","verify_export.py")
    freeze = {"study":plan["study"],"source_sha256":sources,"files_sha256":{n:digest(HERE/n) for n in names}}
    return plan,inputs,prior,proposals,charge,load(past),freeze


def resource(plan, inputs, count, capacity):
    template = plan["cutoff_template"]
    cells = inputs[3]["rows"]
    out = []
    for row in cells:
        if all(row[k] == v for k,v in template.items()):
            work = Q(row["maximum_robust_AC_stock_Wh"][0])*count/template["strings"]
            out.append({"grid_mV":row["grid_mV"],"extra_halfwidth_uV":row["extra_halfwidth_uV"],
                        "cutoff_uV":row["programmed_cutoff_uV"],"scaled_stock_lower_Wh":work,
                        "capacity_margin_Wh":work-capacity})
    need(bool(out), "all settings from the established discharge template")
    return out


def parameters(plan, charge, before, power):
    old = charge["comparison"]["ten_second_mean"]
    per_string = 1000*Q(old["series_pair_terminal_upper_W"])/Q(charge["charge_and_discharge_efficiency"])
    lo,hi = plan["initial_count_bracket"]
    failing, = [r for r in before["counts"] if r["strings"] == lo]
    upper, = [r for r in failing["outcomes"] if r["rounding"] == "upper"]
    need(Q(upper["optimal_cycle_margin_Wh"]) < 0 and min(power,ceil(per_string*lo)) == upper["charge_AC_mW"]
         and hi*per_string >= power >= Q(charge["maximum_fixed_need_W"])*1000,
         "verified excluded and feasible ends of the count search")
    return per_string,lo,hi


def evaluate(plan, inputs, prior, proposals, charge, before, marker):
    analysis,paths = restore(inputs,prior,proposals,literal=False)
    unit,lo,hi = parameters(plan,charge,before,analysis.power)
    key = tuple(before["reoptimized_case"])
    floor = analysis.energy[key][1]
    trace = analysis.raw[key]

    def run(count,rounding):
        ceiling = min(analysis.power,unit*count)
        rating = int(ceiling) if rounding == "lower" else ceil(ceiling)
        weight,supports,w,probes = cyclic_maximum(trace,rating,analysis.power,analysis.cap,analysis.ramp,
                                                  analysis.eta,plan["maximum_dual_probes"])
        path,den = blend(supports,w)
        margin = (Q(sum(path),den)-floor)/WH
        return ({"strings":count,"rounding":rounding,"charge_AC_mW":rating,"dual_weight":weight,"supports":supports,
                 "right_mix_fraction":w,"probes":probes,"optimal_cycle_margin_Wh":margin},path,den)

    trials = []
    while hi-lo > 1:
        count = (hi+lo)//2
        card,_,_ = run(count,"upper")
        trials.append(card)
        if card["optimal_cycle_margin_Wh"] < 0:
            lo = count
        else:
            hi = count
    card,path,den = run(hi,"lower")
    rated = card["charge_AC_mW"]
    if card["optimal_cycle_margin_Wh"] >= 0:
        work,opening,steps = compute_stock(analysis,paths,key,rated,path,den)
        card |= {"common_capacity_Wh":work,"opening_interval_Wh":opening,"native_stock_bins":steps,
                 "scaled_cutoff_settings":resource(plan,inputs,hi,work)}
    return marker | {"last_excluded_count":lo,"first_count_not_excluded":hi,"reoptimized_case":key,
                     "retained_runs":len(paths)-1,"trials":trials,"conservative_witness":card}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs,method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh integer count study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    need(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned count-retune method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first,study = OUT/"first-attempt.json",OUT/"study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first,marker)
        claim(study,evaluate(*inputs,marker))
        print(digest(study))
        return
    need(load(first) == marker and digest(study) == args.study_sha256, "pinned count-retune result")
    if args.action == "replay":
        need(study.read_bytes() == encoded(evaluate(*inputs,marker)), "byte-identical count-retune replay")
        print(args.study_sha256)
    else:
        from audit_count import audit
        sys.stdout.buffer.write(encoded(audit(*inputs,load(study),marker)|{"study_sha256":args.study_sha256}))


if __name__ == "__main__":
    main()
