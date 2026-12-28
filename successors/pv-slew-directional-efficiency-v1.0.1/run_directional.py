"""Certify cyclic efficiency thresholds by minimizing required PV discharge."""

import argparse
from collections import Counter
from fractions import Fraction as Q
import gzip
from itertools import pairwise
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PRIOR = HERE.with_name("pv-slew-hardware-ablation-v1")
FAILED = HERE.with_name("pv-slew-directional-efficiency-v1")
sys.path.insert(0, str(PRIOR))
import run_ablation as parent
from run_ablation import WH, claim, days, digest, encoded, load, need, raw_traces

RECEIPT = OWNER / "docs/results/2026/12-02/pv-slew-hardware-ablation-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
ARCHIVE = OUT / "proposals.json.gz"
FILES = ("protocol.json", "README.md", "run_directional.py", "capture_directional.py", "audit_directional.py")


def bind():
    plan = load(HERE / "protocol.json")
    failed = FAILED / "results/failure.json"
    need(digest(failed) == plan["first_failure_sha256"], "pinned first directional failure")
    record = load(failed)
    inherited = load(FAILED / "freeze.json")
    need(record["status"] == "FAILED_BEFORE_NUMERICAL_OUTCOME"
         and digest(FAILED / "freeze.json") == record["freeze_sha256"]
         and digest(FAILED / "results/first-attempt.json") == record["first_attempt_sha256"]
         and not (FAILED / "results/study.json").exists() and not (FAILED / "results/proposals.json.gz").exists()
         and all(digest(FAILED / p) == h for p, h in inherited["files_sha256"].items())
         and all(plan[k] == v for k, v in load(FAILED / "protocol.json").items() if k != "study"),
         "same experiment and preserved initial source-guard failure")
    need(digest(RECEIPT) == plan["hardware_receipt_sha256"], "pinned hardware receipt")
    receipt = load(RECEIPT)
    need(receipt["byte_identical_replay"] and receipt["independent_audit"]["status"] == "PASS"
         and all(digest(OWNER.parent / p) == h for p, h in receipt["files_sha256_from_research_root"].items()),
         "verified hardware ablation source")
    earlier, solver, context, method = parent.bind()
    outcome = PRIOR / "results/study.json"
    need(digest(PRIOR / "freeze.json") == receipt["freeze_sha256"]
         and load(PRIOR / "freeze.json") == method and digest(outcome) == receipt["study_sha256"]
         and earlier["efficiencies"] == plan["efficiency_checkpoints"], "pinned hardware outcome")
    saved = load(outcome)
    need(sorted({tuple(r["case"][:2]) for r in saved["rows"]}) == list(map(tuple, plan["focus_runs"]))
         and sorted({tuple(r["case"][:2]) for r in saved["rows"] if r["case"][2] == "81/100"})
         == list(map(tuple, plan["focus_runs"])), "exactly the four affected runs at 81 percent")
    freeze = {"study": plan["study"], "hardware_receipt_sha256": plan["hardware_receipt_sha256"],
              "first_failure_sha256": plan["first_failure_sha256"],
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return plan, solver, context, freeze


def runs(plan, context, observed):
    _, _, _, _, stock, ratings, prior, _ = context
    cap, step, *_ = ratings
    traces = {(day, start): raw for day, start, raw, _ in raw_traces(observed, stock["rows"])}
    lower_eff = prior["summary"]["81/100"]
    need(len(traces) == 100 and lower_eff["all_full_recoveries"] == 96 and lower_eff["all_exclusions"] == 4,
         "same sealed source cohort and 81-percent attaining controls")
    for day, start in plan["focus_runs"]:
        raw = traces[day, start]
        target = sum(min(g, cap) for g in raw)
        need(0 < target <= sum(raw), "positive clipped target and nonnegative above-cap surplus")
        for arm in plan["arms"]:
            yield [day, start, arm], raw, cap, step, target


def constraints(raw, step, arm):
    n = len(raw)
    for i, g in enumerate(raw):
        yield ((i, 1), (i+n, -1)), g
    for i in range(1, n):
        if arm != "down_only":
            yield ((i, 1), (i-1, -1)), step
        if arm != "up_only":
            yield ((i-1, 1), (i, -1)), step


def rounding_path(proposed, raw, cap, step, target, arm, scale):
    path = [max(0, min(cap*scale, e)) for e in proposed]
    need(len(path) == len(raw), "one proposed export in every bin")
    if arm != "down_only":
        for i in range(1, len(path)):
            path[i] = min(path[i], path[i-1]+step*scale)
    if arm != "up_only":
        for i in range(len(path)-2, -1, -1):
            path[i] = min(path[i], path[i+1]+step*scale)
    total = sum(path)
    goal = target*scale
    anchor = cap*scale if total < goal else 0
    mix = Q(goal-total, len(path)*anchor-total) if total != goal else Q(0)
    need(0 <= mix <= 1, "convex target adjustment")
    return [(e+mix*(anchor-e))/scale for e in path]


def dual_floor(raw, cap, step, target, arm, weights, multiplier, denominator):
    n = len(raw)
    coefficients = [multiplier]*n+[denominator]*n
    constant = -multiplier*target
    for (row, rhs), weight in zip(constraints(raw, step, arm), weights, strict=True):
        need(type(weight) is int and weight >= 0, "valid nonnegative inequality multiplier")
        constant -= weight*rhs
        for j, value in row:
            coefficients[j] += weight*value
    return max(Q(0), Q(constant+cap*sum(min(0, v) for v in coefficients), denominator))


def summarize(plan, rows):
    report = {}
    for arm in plan["arms"]:
        group = [r for r in rows if r["case"][2] == arm]
        ranges = [list(map(Q, r["minimum_efficiency"])) for r in group]
        largest = [max(p[i] for p in ranges) for i in (0, 1)]
        counts = {}
        for eta in plan["efficiency_checkpoints"]:
            v = Q(eta)
            a = sum(upper <= v for _, upper in ranges)
            b = sum(lower > v for lower, _ in ranges)
            counts[eta] = {"full_runs": 96+a, "excluded_runs": b, "open_runs": len(group)-a-b}
        report[arm] = {"maximum_focus_efficiency": largest,
                       "maximum_all_run_efficiency": [largest[0], max(Q("81/100"), largest[1])],
                       "recovery_counts": counts}
    return report


def direct_violation(raw, step, arm):
    rises = (max(b-a for a, b in pairwise(raw))-step) if arm != "down_only" else 0
    falls = (max(a-b for a, b in pairwise(raw))-step) if arm != "up_only" else 0
    return max(0, rises, falls)


def compute(plan, solver, context, captured, marker):
    ramp, _, compact, clipping, *_ = context
    rows = []
    for case, p in zip(runs(plan, context, days(ramp, compact, clipping)), captured["cases"], strict=True):
        key, raw, cap, step, target = case
        arm = key[2]
        need(key == p["case"] and p["status"] in ("PROPOSED", "FAILED"), "same bounded proposal roster")
        if p["status"] == "PROPOSED":
            scale = solver["microwatts_per_milliwatt"]
            path = rounding_path(p["export_microwatts"], raw, cap, step, target, arm, scale)
            lower = dual_floor(raw, cap, step, target, arm, p["dual_weights"], p["equality_weight"],
                               solver["dual_denominator"])
        else:
            path = [Q(target, len(raw))]*len(raw)
            lower = Q(0)
        excess = sum(raw)-target
        if not excess:
            gap = direct_violation(raw, step, arm)
            lower = max(lower, Q(gap, 2))
            if gap == 0:
                path = list(raw)
        upper = sum(max(Q(0), e-g) for e, g in zip(path, raw, strict=True))
        eta = [d/(excess+d) if excess+d else Q(0) for d in (lower, upper)]
        need(sum(path) == target and 0 <= lower <= upper, "attaining and universal discharge bounds")
        rows.append({"case": key, "bins": len(raw), "proposal_status": p["status"],
                     "excess_input_Wh": Q(excess, WH), "minimum_discharge_Wh": [d/WH for d in (lower, upper)],
                     "minimum_efficiency": eta, "width_target_met": eta[1]-eta[0] <= Q(plan["efficiency_width_target"])})
    return marker | {"rows": rows, "summary": summarize(plan, rows)}


def admit(method, pin):
    need(digest(FREEZE) == pin and load(FREEZE) == method, "pinned directional efficiency method")
    return {"study": method["study"], "freeze_sha256": pin}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "replay", "audit"))
    for flag in ("freeze", "study", "proposal"):
        cli.add_argument(f"--{flag}-sha256")
    args = cli.parse_args()
    plan, solver, context, method = bind()
    if args.action == "seal":
        need(not OUT.exists() and not FREEZE.exists(), "fresh directional efficiency successor")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    marker = admit(method, args.freeze_sha256)
    result = OUT / "study.json"
    need(load(OUT / "first-attempt.json") == marker and digest(result) == args.study_sha256
         and digest(ARCHIVE) == args.proposal_sha256, "pinned first directional capture and proposals")
    captured = json.loads(gzip.decompress(ARCHIVE.read_bytes()))
    need(captured["study"] == plan["study"], "same proposal experiment")
    if args.action == "replay":
        need(result.read_bytes() == encoded(compute(plan, solver, context, captured, marker)), "byte-identical directional replay")
        print(args.study_sha256)
    else:
        from audit_directional import audit
        checked = audit(plan, solver, context, captured, load(result), marker)
        sys.stdout.buffer.write(encoded(checked | marker | {"study_sha256": args.study_sha256,
                                                           "proposal_sha256": args.proposal_sha256}))


if __name__ == "__main__":
    main()
