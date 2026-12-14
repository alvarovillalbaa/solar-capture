"""Certify discharge-only auxiliary thresholds for the unmodified exports."""

import argparse
from fractions import Fraction as Q
from itertools import accumulate
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
PRIOR = HERE.with_name("pv-slew-discharge-aux-v1.1")
RECEIPT = OWNER / "docs/results/2026/12-03/pv-slew-discharge-aux-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0,str(PRIOR))
import run_discharge_aux as parent
from run_discharge_aux import BINS_PER_HOUR, claim, digest, encoded, load, need, restore
from run_standby import capacities, prefix_bounds
from audit_lossy_stock import close


def bind():
    plan = load(HERE/"protocol.json")
    pin = plan["prior_receipt_sha256"]
    proof = load(RECEIPT)
    need(digest(RECEIPT) == pin and proof["status"] == proof["independent_audit"]["status"] == "PASS"
         and proof["byte_identical_replay"], "pinned discharge-only auxiliary evidence")
    sources = proof["files_sha256_from_research_root"] | {str(RECEIPT.relative_to(ROOT)): pin}
    for path, expected in sources.items():
        src = ROOT/path
        need(src.is_relative_to(ROOT) and src.resolve() == src and digest(src) == expected, "confined pinned prior inputs")
    inputs, prior, proposals, _, previous_method = parent.bind()
    path = PRIOR/"results/study.json"
    need(load(PRIOR/"freeze.json") == previous_method and digest(PRIOR/"freeze.json") == proof["freeze_sha256"]
         and digest(path) == proof["study_sha256"], "pinned parent method and power limits")
    names = ("protocol.json","README.md","certify_grid.py","verify_export.py")
    method = {"study": plan["study"], "source_sha256": sources,
              "files_sha256": {name: digest(HERE/name) for name in names}}
    return inputs, prior, proposals, load(path), method


def shifted(path, scale, draw):
    cost = draw/BINS_PER_HOUR
    unit = scale*cost.denominator
    debit = scale*cost.numerator
    return [x*cost.denominator - debit*(x<0) for x in path], unit


def constraints(paths, draw):
    start = end = depth = None
    for key, (path, scale) in paths.items():
        native, unit = shifted(path,scale,draw)
        (a,b,d,gain), (i,j,(u,v)) = prefix_bounds(native)
        need(gain >= 0, "fixed cycle remains feasible at this draw")
        if start is None or Q(a,unit) > start[0]:
            start = Q(a,unit),(key,0,i)
        if end is None or Q(b,unit) > end[0]:
            end = Q(b,unit),(key,j,len(path))
        if depth is None or Q(d,unit) > depth[0]:
            depth = Q(d,unit),(key,u,v)
    return start,end,depth


def characterize(paths, cap, cycle, cycle_run, cached):
    draw = cycle
    path,_ = paths[cycle_run]
    kind, spans = "cycle",[(cycle_run,0,len(path))]
    while True:
        if draw not in cached:
            cached[draw] = constraints(paths,draw)
        (a,first),(b,last),(d,internal) = cached[draw]
        if max(a+b,d) <= cap:
            return {"draw_W": draw, "common_opening_interval_Wh": [a,cap-b], "limiting_kind": kind, "spans": spans}
        kind, spans = ("drawdown",[internal]) if d > a+b else ("shared_opening",[first,last])
        old, active = Q(0),0
        for key,i,j in spans:
            path,scale = paths[key]
            old += Q(sum(path[i:j]),scale)
            active += sum(x<0 for x in path[i:j])
        need(active > 0, "violated cut depends on discharge activation")
        ceiling = (cap+old)*BINS_PER_HOUR/active
        need(0 <= ceiling < draw, "each violated affine cut tightens the upper bound")
        draw = ceiling


def evaluate(inputs, prior, proposals, before, marker):
    _, paths = restore(inputs,prior,proposals,literal=False)
    cycle, cycle_run = Q(before["fixed_cycle_upper_W"]),tuple(before["fixed_limiting_run"])
    cached = {}
    cards = [{"capacity_Wh": cap, "settings": settings} | characterize(paths,cap,cycle,cycle_run,cached)
             for cap,settings in capacities(prior)]
    return marker | {"capacity_thresholds": cards, "fixed_cycle_upper_W": cycle}


def audit(inputs, prior, proposals, before, result, marker):
    need(all(result[k] == v for k,v in marker.items()) and Q(result["fixed_cycle_upper_W"]) == Q(before["fixed_cycle_upper_W"]),
         "same cutoff-grid marker and fixed cycle upper bound")
    _, paths = restore(inputs,prior,proposals,literal=True)
    counts = 0
    for card,(cap,settings) in zip(result["capacity_thresholds"],capacities(prior),strict=True):
        draw = Q(card["draw_W"])
        opens = list(map(Q,card["common_opening_interval_Wh"]))
        need(Q(card["capacity_Wh"]) == cap and card["settings"] == settings and 0 <= opens[0] <= opens[1] <= cap,
             "same resource limits and common opening")
        floor = reserve = Q(0)
        loss = draw/BINS_PER_HOUR
        for path,scale in paths.values():
            unit = scale*loss.denominator
            native = [x*loss.denominator - scale*loss.numerator if x<0 else x*loss.denominator for x in path]
            walk = list(accumulate(native,initial=0))
            floor = max(floor,Q(-min(walk),unit))
            reserve = max(reserve,Q(max(walk)-walk[-1],unit))
            for opening in opens:
                close(native,unit,opening,cap)
            counts += len(native)*len(opens)
        need(opens == [floor,cap-reserve], "exact literal opening endpoints")
        spans = card["spans"]
        kind = card["limiting_kind"]
        need(len(spans) == (2 if kind == "shared_opening" else 1), "tight cut interval count")
        total, length = Q(0),0
        for key,i,j in spans:
            path,scale = paths[tuple(key)]
            need(0 <= i <= j <= len(path), "tight cut native window")
            n = sum(x<0 for x in path[i:j])
            length += n
            total += Q(sum(path[i:j]),scale)-n*loss
        need(length > 0 and 0 <= draw <= Q(before["fixed_cycle_upper_W"]), "active limiting inequality within the cycle ceiling")
        if kind == "cycle":
            key,i,j = spans[0]
            need((i,j) == (0,len(paths[tuple(key)][0])) and total == 0, "tight full stock-cycle cut")
        elif kind == "shared_opening":
            need(spans[0][1] == 0 and spans[1][2] == len(paths[tuple(spans[1][0])][0]) and total == -cap,
                 "tight common opening bound")
        else:
            need(kind == "drawdown" and total == -cap, "tight stock drawdown")
    return {"status": "PASS", "stock_steps_closed": counts, "thresholds_checked": len(result["capacity_thresholds"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("seal","capture","replay","audit"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    inputs, prior, proposals, before, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh fixed-export cutoff proof")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    need(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned fixed-export cutoff method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first, study = OUT/"first-attempt.json",OUT/"study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first,marker)
        claim(study,evaluate(inputs,prior,proposals,before,marker))
        print(digest(study))
        return
    need(load(first) == marker and digest(study) == args.study_sha256, "pinned fixed-export cutoff result")
    if args.action == "replay":
        need(study.read_bytes() == encoded(evaluate(inputs,prior,proposals,before,marker)), "byte-identical cutoff replay")
        print(args.study_sha256)
    else:
        sys.stdout.buffer.write(encoded(audit(inputs,prior,proposals,before,load(study),marker)
                                        | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
