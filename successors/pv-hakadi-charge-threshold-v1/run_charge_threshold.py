"""Certify a minimum charger rating at the first modeled Hakadi count."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
PARENT = HERE.with_name("pv-hakadi-retuned-count-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/pv-hakadi-retuned-count-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_charge_threshold.py", "audit_charge_threshold.py", "verify_export.py")

sys.path.insert(0, str(PARENT))
import run_count as parent
from run_count import WH, blend, claim, compute_stock, cyclic_maximum, digest, encoded, load, need, resource, restore


def bind():
    plan = load(HERE / "protocol.json")
    receipt = load(RECEIPT)
    pin = plan["count_receipt_sha256"]
    need(digest(RECEIPT) == pin and receipt["exact_replay"]
         and receipt["status"] == receipt["independent_audit"]["status"] == "PASS", "pinned count study")
    sources = receipt["files_sha256_from_research_root"] | {str(RECEIPT.relative_to(ROOT)): pin}
    for path, expected in sources.items():
        src = ROOT / path
        need(src.is_relative_to(ROOT) and src.resolve() == src and digest(src) == expected, "confined pinned prior inputs")
    count_plan, inputs, prior, proposals, charge, _, frozen = parent.bind()
    before = PARENT / "results/study.json"
    need(load(PARENT / "freeze.json") == frozen and digest(PARENT / "freeze.json") == receipt["freeze_sha256"]
         and digest(before) == receipt["study_sha256"] and load(PARENT / "results/first-attempt.json") == {
             "study": count_plan["study"], "freeze_sha256": receipt["freeze_sha256"]}, "pinned count first capture")
    freeze = {"study": plan["study"], "source_sha256": sources,
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return plan, count_plan, inputs, prior, proposals, charge, load(before), freeze


def solve(analysis, key, rating, limit):
    scale = rating.denominator
    trace = [g * scale for g in analysis.raw[key]]
    weight, supports, mixture, probes = cyclic_maximum(trace, rating.numerator, analysis.power * scale,
                                                       analysis.cap * scale, analysis.ramp * scale, analysis.eta, limit)
    path, blend_scale = blend(supports, mixture)
    den = scale * blend_scale
    margin = (Q(sum(path), den) - analysis.energy[key][1]) / WH
    return ({"charge_AC_mW": rating, "power_coordinate_scale": scale, "dual_weight": weight, "supports": supports,
             "right_mix_fraction": mixture, "probes": probes, "optimal_cycle_margin_Wh": margin}, path, den)


def bounds(before, charge, analysis):
    lo_count, hi_count = (before[key] for key in ("last_excluded_count", "first_count_not_excluded"))
    excluded, = [trial for trial in before["trials"] if trial["strings"] == lo_count]
    high = before["conservative_witness"]
    key = tuple(before["reoptimized_case"])
    need(hi_count == lo_count + 1 and Q(excluded["optimal_cycle_margin_Wh"]) < 0
         and Q(high["optimal_cycle_margin_Wh"]) > 0 and high["charge_AC_mW"] == analysis.power,
         "strict adjacent-string bracket from the first count study")
    retained = max(Q(row["fixed_AC_minimum_W"]) * 1000 for row in charge["runs"] if tuple(row["run"]) != key)
    need(retained < excluded["charge_AC_mW"], "99 fixed schedules close throughout the bracket")
    return key, excluded["charge_AC_mW"], analysis.power, retained


def evaluate(plan, count_plan, inputs, prior, proposals, charge, before, marker):
    analysis, paths = restore(inputs, prior, proposals, literal=False)
    key, lo, hi, retained = bounds(before, charge, analysis)
    trials = []

    def at(rating):
        solved = solve(analysis, key, Q(rating), plan["maximum_dual_probes"])
        c = solved[0]
        trials.append({name: c[name] for name in ("charge_AC_mW", "optimal_cycle_margin_Wh", "probes")})
        return solved

    lower, upper = at(lo), at(hi)
    for grid in (1, plan["milliwatt_subdivisions"]):
        left, right = int(lower[0]["charge_AC_mW"] * grid), int(upper[0]["charge_AC_mW"] * grid)
        need(left < right and left == lower[0]["charge_AC_mW"] * grid
             and right == upper[0]["charge_AC_mW"] * grid, "bracket lies on the current grid")
        while right - left > 1:
            mid = (left + right) // 2
            test = at(Q(mid, grid))
            if test[0]["optimal_cycle_margin_Wh"] < 0:
                left, lower = mid, test
            else:
                right, upper = mid, test
        x, y = lower[0]["optimal_cycle_margin_Wh"], upper[0]["optimal_cycle_margin_Wh"]
        intersection = Q(left, grid) + Q(-x, y - x) / grid
        chord = at(intersection) if intersection < Q(right, grid) else upper
        need(chord[0]["optimal_cycle_margin_Wh"] >= 0, "joint concavity preserves the chord feasibility")
        if chord[0]["optimal_cycle_margin_Wh"] == 0:
            upper = chord
            break
        if grid != 1:
            upper = chord
    witness, path, den = upper
    rating = witness["charge_AC_mW"]
    work, opening, steps = compute_stock(analysis, paths, key, rating, path, den)
    count = before["first_count_not_excluded"]
    capacity = Q(before["conservative_witness"]["common_capacity_Wh"])
    measured = Q(charge["comparison"]["ten_second_mean"]["series_pair_terminal_upper_W"])
    needed = rating * Q(charge["charge_and_discharge_efficiency"]) / (1000 * count)
    return marker | {
        "reoptimized_case": key, "retained_runs": len(paths) - 1, "strings": count,
        "strict_exclusion": lower[0], "witness": witness, "candidate_is_exact": witness["optimal_cycle_margin_Wh"] == 0,
        "common_capacity_Wh": work, "opening_interval_Wh": opening, "native_stock_bins": steps,
        "prior_capacity_margin_Wh": capacity - work, "retained_profiles_maximum_charge_AC_W": retained / 1000,
        "charge_converter_headroom_W": Q(analysis.power, 1000) - rating / 1000,
        "per_string_measured_terminal_ceiling_W": measured, "per_string_required_terminal_W": needed,
        "fractional_terminal_power_reduction": 1 - needed / measured,
        "scaled_cutoff_settings": resource(count_plan, inputs, count, work), "evaluated_chargers": trials,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh charge threshold study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned charge threshold method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(study, evaluate(*inputs, marker))
        print(digest(study))
        return
    need(load(first) == marker and digest(study) == args.study_sha256, "pinned charge threshold result")
    if args.action == "replay":
        need(study.read_bytes() == encoded(evaluate(*inputs, marker)), "byte-identical charge threshold replay")
        print(args.study_sha256)
    else:
        from audit_charge_threshold import audit
        sys.stdout.buffer.write(encoded(audit(*inputs, load(study), marker) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
