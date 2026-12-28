"""Invert an active finite-stock interval on one retained TalTech run."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
FREEZE = HERE / "freeze.json"
RESULT = HERE / "proof.json"
FIRST = HERE / "first-attempt.json"
sys.path.insert(0, str(HERE.parent))
import run_charge_threshold as parent
from run_charge_join import invert
from run_charge_threshold import WH, blend, claim, compute_stock, digest, encoded, load, need, restore, solve
from audit_charge_threshold import verify_optimum
from audit_retune import audit_stock


def bind():
    plan = load(HERE / "protocol.json")
    *inputs, earlier_method = parent.bind()
    before = parent.OUT / "study.json"
    pin = plan["threshold_freeze_sha256"]
    need(digest(parent.FREEZE) == pin and load(parent.FREEZE) == earlier_method
         and digest(before) == plan["threshold_study_sha256"], "pinned parent threshold method and result")
    marker = {"study": earlier_method["study"], "freeze_sha256": pin}
    need(load(parent.OUT / "first-attempt.json") == marker, "same first threshold capture")
    method = {"study": plan["study"], "threshold_study_sha256": digest(before),
              "files_sha256": {name: digest(HERE / name) for name in ("protocol.json", "prove_stock_cut.py")}}
    return plan, inputs, load(before), method


def problem(plan, inputs, threshold, literal):
    p, _, recorded, prior, proposals, _, count = inputs
    analysis, paths = restore(recorded, prior, proposals, literal=literal)
    key = tuple(threshold["reoptimized_case"])
    fixed = tuple(plan["fixed_run"])
    start, stop = plan["native_intervals"]
    increments, scale = paths[fixed]
    need(key != fixed and 0 <= start < stop <= len(increments), "confined cut in a retained export")
    capacity = Q(count["conservative_witness"]["common_capacity_Wh"])
    return p, analysis, paths, key, capacity, count["conservative_witness"], increments[start:stop], scale


def evaluate(plan, inputs, threshold, marker):
    p, analysis, paths, key, target, original, path, scale = problem(plan, inputs, threshold, literal=False)
    debit = sum(-x for x in path if x < 0)
    deficit = Q(debit) - target * scale
    need(deficit > 0, "registered cut needs some replenishment")
    lower = invert(path, deficit) * WH / (scale * analysis.eta)
    root = Q(threshold["witness"]["charge_AC_mW"])
    rating = max(lower, root)
    need(root < lower <= analysis.power, "finite-stock cut strictly improves the cyclic rating bound")
    if rating == analysis.power:
        witness = original
        path, den = blend(witness["supports"], Q(witness["right_mix_fraction"]))
    else:
        witness, path, den = solve(analysis, key, rating, p["maximum_dual_probes"])
    work, opening, steps = compute_stock(analysis, paths, key, rating, path, den)
    return marker | {"fixed_run": plan["fixed_run"], "native_intervals": plan["native_intervals"],
                     "capacity_target_Wh": target, "minimum_cut_charge_AC_mW": lower,
                     "witness_rating_AC_mW": rating, "reuse_parent_witness": rating == analysis.power,
                     "witness": None if rating == analysis.power else witness,
                     "common_capacity_Wh": work, "opening_interval_Wh": opening, "native_stock_bins": steps,
                     "exact_at_target": work <= target and Q(witness["optimal_cycle_margin_Wh"]) >= 0}


def audit(plan, inputs, threshold, result, marker):
    need(all(result[k] == v for k, v in marker.items()), "same finite-stock capture")
    p, analysis, paths, key, target, original, cut, scale = problem(plan, inputs, threshold, literal=True)
    bound, rating = (Q(result[k]) for k in ("minimum_cut_charge_AC_mW", "witness_rating_AC_mW"))
    root = Q(threshold["witness"]["charge_AC_mW"])
    threshold_ticks = bound * scale * analysis.eta / WH
    exact_loss = -sum((min(Q(value), threshold_ticks) for value in cut), Q(0)) / scale
    need(root < bound == rating <= analysis.power and result["native_intervals"] == plan["native_intervals"]
         and result["fixed_run"] == plan["fixed_run"] and Q(result["capacity_target_Wh"]) == target
         and exact_loss == target and any(x >= threshold_ticks for x in cut),
         "the literal stock cut is tight and strictly worse at every lower rating")
    if result["reuse_parent_witness"]:
        need(rating == analysis.power and result["witness"] is None, "exact high-rating parent witness retained")
        # The parent archive already certifies this optimum at the same charger.
        original = original | {"power_coordinate_scale": 1}
        witness = original
    else:
        witness = result["witness"]
        need(rating == Q(witness["charge_AC_mW"]), "profile tested at the exact cut rate")
    margin, export, support_bins = verify_optimum(analysis, key, witness, p["maximum_dual_probes"])
    steps = audit_stock(analysis, paths, key, rating, export, result)
    need(result["exact_at_target"] == (margin >= 0 and Q(result["common_capacity_Wh"]) <= target),
         "exact finite-stock target feasibility")
    return {"status": "PASS", "weighted_support_bins": support_bins, "stock_steps_closed": steps,
            "exact_at_target": result["exact_at_target"]}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not FIRST.exists() and not RESULT.exists(), "fresh finite-stock cut proof")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned finite-stock cut method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    if args.action == "capture":
        claim(FIRST, marker)
        claim(RESULT, evaluate(*inputs, marker))
        print(digest(RESULT))
        return
    need(load(FIRST) == marker and digest(RESULT) == args.study_sha256, "pinned finite-stock cut result")
    if args.action == "replay":
        need(RESULT.read_bytes() == encoded(evaluate(*inputs, marker)), "byte-identical finite-stock cut replay")
        print(args.study_sha256)
    else:
        sys.stdout.buffer.write(encoded(audit(*inputs, load(RESULT), marker) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
