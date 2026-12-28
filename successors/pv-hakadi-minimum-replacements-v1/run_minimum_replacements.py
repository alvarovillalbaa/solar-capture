"""Certify a minimum replacement roster for the TalTech finite-stock target."""

import argparse
from fractions import Fraction as Q
from itertools import accumulate
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
PARENT = HERE.with_name("pv-hakadi-august-retune-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/pv-hakadi-august-retune-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(PARENT))
import run_august_retune as parent
from run_august_retune import (WH, claim, clipped, combine, digest, encoded, greatest, load, measure, need, problem,
                              reconstruct_reference, stock_track)
from audit_august_retune import common, cuts, literal_reference, track
from audit_charge_threshold import verify_optimum
from audit_lossy_stock import close
from audit_slew import cones


def bind():
    plan = load(HERE / "protocol.json")
    receipt = load(RECEIPT)
    pin = plan["august_receipt_sha256"]
    need(digest(RECEIPT) == pin and receipt["exact_replay"] and receipt["status"] == receipt["independent_audit"]["status"] == "PASS",
         "pinned August retune proof")
    sources = receipt["files_sha256_from_research_root"] | {str(RECEIPT.relative_to(ROOT)): pin}
    for name, expected in sources.items():
        path = ROOT / name
        need(path.resolve() == path and path.is_relative_to(ROOT) and digest(path) == expected, "confined pinned prior inputs")
    _, inputs, threshold, fixed, method = parent.bind()
    before = parent.OUT / "study.json"
    need(load(parent.FREEZE) == method and digest(parent.FREEZE) == receipt["freeze_sha256"]
         and digest(before) == receipt["study_sha256"] and not load(before)["attains_target"], "initial August attempt retained")
    freeze = {"study": plan["study"], "source_sha256": sources,
              "files_sha256": {name: digest(HERE / name) for name in ("protocol.json", "README.md", "run_minimum_replacements.py")}}
    return plan, inputs, threshold, fixed, freeze


def violation_union(path, scale, capacity):
    events = [0] * (len(path) + 1)
    stock = peak = 0
    start = 0
    threshold = capacity * scale
    for end, delta in enumerate(path, 1):
        stock += delta
        if stock > peak:
            peak, start = stock, end
        if peak - stock > threshold:
            events[start] += 1
            events[end] -= 1
    return tuple(value > 0 for value in accumulate(events[:-1]))


def redistribute(a, key, reference, scale, path, cap, rate, variants, envelope, assess):
    raw = a.raw[key]
    required = Q(a.energy[key][1]) * scale
    high = sum(reference)
    need(high >= required, "stock-equivalent reference preserves the service floor")
    offending = violation_union(*path, cap)
    masks = {
        "all_bins": (True,) * len(raw),
        "violating_intervals": offending,
        "violating_unclipped_bins": [active and (g * scale - e) < rate * scale
                                     for active, g, e in zip(offending, raw, reference, strict=True)],
        "discharge_bins": [e > g * scale for g, e in zip(raw, reference, strict=True)],
    }
    stats = []
    best = None
    for variant in variants:
        hull = envelope([0 if lower else e for lower, e in zip(masks[variant], reference, strict=True)], a.ramp * scale)[1]
        low = sum(hull)
        share = Q(1) if low >= required else (high - required) / (high - low)
        n, d = share.numerator, share.denominator
        waveform = [(d - n) * x + n * y for x, y in zip(reference, hull, strict=True)]
        den = scale * d
        cut, candidate_path = assess(key, waveform, den)
        surplus = (Q(sum(waveform), den) - a.energy[key][1]) / WH
        trial = {"variant": variant, "mix": share, "service_surplus_Wh": surplus, "drawdown_Wh": cut[2],
                 "cycle_gain_Wh": cut[3]}
        stats.append(trial)
        if best is None or cut[2] < best[0][2]:
            best = cut, candidate_path, trial | {"export_coordinate_scale": den, "export_ticks": waveform}
    return stats, best


def evaluate(plan, inputs, threshold, fixed, marker, literal=False):
    inherited, a, paths, june, _, _, _, rating, june_export = problem(inputs, threshold, fixed, literal)
    target = Q(fixed["capacity_target_Wh"])
    measure_stock = (lambda t: cuts(*t)) if literal else (lambda t: measure(t)[0])
    envelope = cones if literal else greatest
    joint = common if literal else combine

    def assess(key, wave, scale):
        path = (track(a, key, wave, scale, rating) if literal else stock_track(a.raw[key], wave, scale, rating, a.eta))
        return measure_stock(path), path

    weighted_bins = 0
    if literal:
        margin, _, weighted_bins = verify_optimum(a, june, threshold["witness"], inherited["maximum_dual_probes"])
        need(margin == 0, "June 22 retains its exact rating lower bound")
    june_assessment, june_path = assess(june, *june_export)
    roster = {}
    completed = {june: (june_assessment, june_path)}
    trials = []
    for key, archive in sorted(paths.items()):
        archived = clipped(archive, rating, a.eta)
        before = measure_stock(archived)
        if key == june:
            need(before[3] < 0 and june_assessment[3] >= 0, "original June profile cannot close at the exact lower rating")
            roster[key] = {"run": key, "reason": "negative_cycle", "obstruction_Wh": -before[3]}
        elif before[2] > target:
            need(before[3] >= 0, "stock-only excluded run closes without a stock limit")
            roster[key] = {"run": key, "reason": "drawdown", "obstruction_Wh": before[2] - target}
            base, den = (literal_reference(a.raw[key], *archived, a) if literal
                         else reconstruct_reference(a.raw[key], archived, a, envelope))
            _, eq = assess(key, base, den)
            need(all(x * archived[1] == y * eq[1] for x, y in zip(eq[0], archived[0], strict=True)), "stock-equivalent reference preserved")
            rows, (cut, path, witness) = redistribute(a, key, base, den, archived, target, rating, plan["variants"], envelope, assess)
            need(all(after <= value for after, value in zip(cut[:3], before[:3], strict=True)) and cut[3] >= before[3],
                 "reduced export cannot worsen any stock constraint")
            completed[key] = cut, path
            trials.append({"run": key, "before_drawdown_Wh": before[2], "candidates": rows, "witness": witness})
        else:
            completed[key] = before, archived
    need(len(completed) == len(paths) == 100 and all(c[3] >= 0 for c, _ in completed.values()),
         "all scheduled runs reach cyclic service")
    fixed_lower, _ = joint([c for k, (c, _) in completed.items() if k not in roster])
    capacity, opening = joint([c for c, _ in completed.values()])
    steps = 0
    if literal:
        for _, (inc, scale) in completed.values():
            for value in opening:
                close(inc, scale, value, capacity)
                steps += len(inc)
    summary = marker | {"charge_AC_mW": rating, "strings": threshold["strings"], "target_capacity_Wh": target,
                        "compulsory_replacements": list(roster.values()), "fixed_runs": len(paths) - len(roster),
                        "fixed_roster_lower_Wh": fixed_lower, "common_capacity_Wh": capacity,
                        "opening_interval_Wh": opening, "retune_trials": trials,
                        "attains_target_with_minimum_replacements": capacity <= target,
                        "attains_fixed_roster_stock_lower": capacity == fixed_lower}
    return summary, {"status": "PASS", "weighted_June_support_bins": weighted_bins, "stock_steps_closed": steps,
                     "compulsory_replacements": len(roster), "attains_target_with_minimum_replacements": capacity <= target}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh replacement cardinality study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned replacement method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        value, _ = evaluate(*inputs, marker)
        claim(study, value)
        print(digest(study))
        return
    need(load(first) == marker and digest(study) == args.study_sha256, "pinned replacement result")
    result, audit = evaluate(*inputs, marker, literal=args.action == "audit")
    need(study.read_bytes() == encoded(result), "same exact sealed replacement result")
    if args.action == "audit":
        sys.stdout.buffer.write(encoded(audit | {"study_sha256": args.study_sha256}))
    else:
        print(args.study_sha256)


if __name__ == "__main__":
    main()
