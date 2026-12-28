"""Verify capacity bounds and replay frozen PV reoptimization proposals."""

import argparse
from fractions import Fraction as Q
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
PARENT = HERE.with_name("pv-slew-lossy-stock-v1")
RECEIPT = OWNER / "docs/results/2026/12-02/pv-slew-lossy-stock-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(PARENT))
import run_lossy_stock as fixed
from run_lossy_stock import WH, claim, digest, encoded, greatest, load, need, stock_cut

FLOORS = ("opening_floor_Wh", "headroom_floor_Wh", "range_floor_Wh")


def bind():
    plan = load(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned fixed-profile verification")
    proof = load(RECEIPT)
    need(proof["status"] == proof["independent_audit"]["status"] == "PASS" and proof["byte_identical_replay"]
         and all(digest(ROOT / p) == h for p, h in proof["files_sha256_from_research_root"].items()),
         "verified fixed-profile results and source")
    prev, inputs, freeze = fixed.bind()
    p = PARENT / "results/study.json"
    need(load(PARENT / "freeze.json") == freeze and digest(PARENT / "freeze.json") == proof["freeze_sha256"]
         and digest(p) == proof["study_sha256"] and prev["run_count"] == 100, "same frozen lossy cohort")
    base = load(p)
    upper = Q(base["ratings"]["inherited"]["usable_deliverable_Wh"])
    need(Q(base["ratings"]["inherited"]["AC_charge_W"]) == Q(inputs[6][2], 1000)
         and Q(base["mandatory_AC_discharge_W"]) == Q(inputs[6][2], 1000)
         and inputs[-1] == Q(81, 100), "same converter and two-way efficiency")
    files = ("protocol.json", "README.md", "run_reopt.py", "propose_reopt.py", "audit_reopt.py")
    return plan, inputs, base, upper, {"study": plan["study"], "parent_receipt_sha256": pin,
                                       "files_sha256": {p: digest(HERE / p) for p in files}}


def measured(inputs, literal=False):
    p, ramp, source, compact, clipping, stock, *_ = inputs
    if literal:
        from run_stock import literal_days
        days = literal_days(source, compact, clipping)
    else:
        days = fixed.dispatch.days(ramp, compact, clipping)
    return {(date, start): g for date, start, g, _ in fixed.raw_traces(days, stock["rows"])}


def target(plan, row, raw, cap):
    retained = sum(min(cap, g) for g in raw)-Q(row["retained_export_loss_Wh"])*WH
    return retained, retained-Q(plan["target_shortfall_Wh_per_run"])*WH


def variables(deck):
    start = 2
    for key, raw, floor in deck:
        n = len(raw)
        yield key, raw, floor, start, [0, *range(start+n, start+2*n-1), 0]
        start += 2*n-1


def system(deck, cap, ramp, power, eta):
    yield ((0, 1), (1, -1)), 0
    a, b = eta.numerator, eta.denominator
    for _, raw, floor, first, stock in variables(deck):
        for i, g in enumerate(raw):
            e = first+i
            x, y = stock[i:i+2]
            yield ((x, -b), (y, b)), a*power
            yield ((x, -b), (y, b), (e, a)), a*g
            yield ((x, -1), (y, 1), (e, 1)), g
            if i:
                yield ((x, 1), (1, -1)), 0
                yield ((e, 1), (e-1, -1)), ramp
                yield ((e, -1), (e-1, 1)), ramp
        yield tuple((first+i, -1) for i in range(len(raw))), -floor


def box(deck, cap, power, upper):
    size = upper*WH
    values = [size, size]
    for _, raw, _ in deck:
        values.extend(min(cap, g+power) for g in raw)
        values.extend([size]*(len(raw)-1))
    return values


def lower_bound(deck, ratings, eta, upper, weights, unit):
    cap, step, power = ratings[:3]
    bounds = box(deck, cap, power, upper)
    residual = [0]*len(bounds)
    residual[1] = -unit
    total = Q(0)
    for (terms, rhs), weight in zip(system(deck, cap, step, power, eta), weights, strict=True):
        need(type(weight) is int and weight >= 0, "nonnegative integer multipliers")
        if weight:
            total += weight*rhs
            for col, value in terms:
                residual[col] -= weight*value
    total += sum(max(0, r)*b for r, b in zip(residual, bounds, strict=True))
    return -total/(WH*unit)


def summary(rows):
    maxima = [max(Q(row[name]) for row in rows.values()) for name in FLOORS]
    ca = max(maxima[0]+maxima[1], maxima[2])
    keys = [key for key, row in rows.items()
            if ((ca == maxima[2] and Q(row[FLOORS[2]]) == maxima[2])
                or (ca == maxima[0]+maxima[1] and any(Q(row[f]) == m for f, m in zip(FLOORS[:2], maxima[:2], strict=True))))]
    return ca, [maxima[0], ca-maxima[1]], sorted(keys)


def adjudicate(plan, base, raw, ratings, eta, upper, proposal):
    cap, step, power = ratings[:3]
    rows = {(r["date"], r["start_quarter"]): r for r in base["rows"]}
    selected = [tuple(k) for k in proposal["selected"]]
    values = proposal["export_microwatts"]
    need(len(selected) == len(set(selected)) == len(values) and set(selected) <= rows.keys(), "admitted finite cut set")
    deck = [(k, raw[k], target(plan, rows[k], raw[k], cap)[1]) for k in selected]
    lower = lower_bound(deck, ratings, eta, upper, proposal["dual_integers"], plan["dual_integer_scale"])
    cuts = {k: r["ratings"]["inherited"] for k, r in rows.items()}
    shortfalls = []
    quantum = plan["export_integer_scale_per_mW"]
    for k, path in zip(selected, values, strict=True):
        g = raw[k]
        retain, floor = target(plan, rows[k], g, cap)
        limit = [max(0, min(cap*quantum, (x+power)*quantum, e)) for x, e in zip(g, path, strict=True)]
        export = greatest(limit, step*quantum)[1]
        need(sum(export) >= floor*quantum, "rounded export meets the energy floor")
        gaps = [x*quantum-e for x, e in zip(g, export, strict=True)]
        cuts[k] = stock_cut(gaps, quantum, eta, Q(power, 1000))
        shortfalls.append(max(Q(0), (retain-Q(sum(export), quantum))/WH))
    supported, opening, binding = summary(cuts)
    need(lower <= min(upper, supported), "ordered necessary and sufficient capacity")
    return {"selected": selected, "lower_capacity_Wh": lower, "witness_capacity_Wh": supported,
            "common_opening_interval_Wh": opening, "binding_witness_runs": binding,
            "maximum_per_run_shortfall_Wh": max(shortfalls, default=Q(0))}


def compute(plan, inputs, base, upper, capture, mark):
    need(capture["study"] == plan["study"] and 0 < len(capture["proposals"]) <= plan["candidate_rounds"],
         "bounded registered proposal sequence")
    raw = measured(inputs)
    ratings, eta = inputs[6], inputs[-1]
    cards = [adjudicate(plan, base, raw, ratings, eta, upper, r) for r in capture["proposals"]]
    winner = min(range(len(cards)), key=lambda i: cards[i]["witness_capacity_Wh"])
    lower = max(r["lower_capacity_Wh"] for r in cards)
    s = cards[winner]
    need(s["witness_capacity_Wh"] <= upper, "certified improvement over retained schedules")
    return mark | {"rounds": cards, "selected_round": winner, "minimum_capacity_Wh": [lower, s["witness_capacity_Wh"]],
                   "frozen_capacity_Wh": upper, "common_opening_interval_Wh": s["common_opening_interval_Wh"],
                   "runs": len(raw), "AC_converter_W": Q(ratings[2], 1000),
                   "tolerance_Wh_per_run": Q(plan["target_shortfall_Wh_per_run"])}


def marker(plan, freeze, pin):
    need(digest(FREEZE) == pin and load(FREEZE) == freeze, "pinned reoptimization method")
    return {"study": plan["study"], "freeze_sha256": pin}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--proposal-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, inputs, base, upper, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh stock reoptimization")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    mark = marker(plan, freeze, args.freeze_sha256)
    result, proposals = OUT / "study.json", OUT / "proposals.json.gz"
    need(load(OUT / "first-attempt.json") == mark and digest(result) == args.study_sha256
         and digest(proposals) == args.proposal_sha256, "pinned first reoptimization result and proposals")
    capture = json.loads(gzip.decompress(proposals.read_bytes()))
    if args.action == "audit":
        from audit_reopt import audit
        print(encoded(audit(plan, inputs, base, upper, capture, load(result), mark)
                      | {"study_sha256": args.study_sha256}).decode(), end="")
    else:
        need(result.read_bytes() == encoded(compute(plan, inputs, base, upper, capture, mark)),
             "byte-identical storage reoptimization")
        print(args.study_sha256)


if __name__ == "__main__":
    main()
