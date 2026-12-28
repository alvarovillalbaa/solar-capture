"""Reallocate August 29 exports at the exact TalTech charge threshold."""

import argparse
from fractions import Fraction as Q
from math import lcm
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
PARENT = HERE.with_name("pv-hakadi-charge-threshold-v1")
RECEIPTS = OWNER / "docs/results/2026/12-03"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_august_retune.py", "audit_august_retune.py", "verify_export.py")

sys.path.insert(0, str(PARENT))
import run_charge_threshold as parent
from run_charge_threshold import WH, blend, claim, digest, encoded, load, need, restore
from run_retune import prefix_bounds, stock_ticks
from run_charge_join import greatest


def bind():
    plan = load(HERE / "protocol.json")
    sources = {}
    receipts = {}
    for kind in ("threshold", "stock-cut"):
        path = RECEIPTS / f"pv-hakadi-charge-{kind}-verification.json"
        pin = plan[f"{kind.replace('-', '_')}_receipt_sha256"]
        report = load(path)
        need(digest(path) == pin and report["exact_replay"] and report["status"] == report["independent_audit"]["status"] == "PASS",
             "pinned charger and stock-cut proofs")
        for name, expected in report["files_sha256_from_research_root"].items():
            need(name not in sources or sources[name] == expected, "same shared input bindings")
            sources[name] = expected
        sources[str(path.relative_to(ROOT))] = pin
        receipts[kind] = report
    for name, pin in sources.items():
        path = ROOT / name
        need(path.resolve() == path and path.is_relative_to(ROOT) and digest(path) == pin, "confined pinned prior inputs")
    *inputs, method = parent.bind()
    before = PARENT / "results/study.json"
    cut = PARENT / "stock-cut-v1/proof.json"
    threshold = load(before)
    fixed = load(cut)
    need(load(parent.FREEZE) == method and digest(parent.FREEZE) == receipts["threshold"]["freeze_sha256"]
         and digest(before) == receipts["threshold"]["study_sha256"] and threshold["candidate_is_exact"]
         and digest(cut) == receipts["stock-cut"]["study_sha256"], "same exact charger threshold and active stock cut")
    freeze = {"study": plan["study"], "source_sha256": sources,
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return plan, inputs, threshold, fixed, freeze


def clipped(track, rating, eta):
    samples, scale = track
    limit = rating * eta * scale / WH
    return [min(x * limit.denominator, limit.numerator) for x in samples], scale * limit.denominator


def stock_track(raw, export, scale, rating, eta):
    units = lcm(scale, rating.denominator)
    factor = units // scale
    charge = int(rating * units)
    return [stock_ticks(g * units, e * factor, charge, eta) for g, e in zip(raw, export, strict=True)], units * eta.denominator * WH


def measure(track):
    inc, scale = track
    values, where = prefix_bounds(inc)
    return tuple(Q(x, scale) for x in values), where


def combine(stock):
    a, b, d = (max(row[i] for row in stock) for i in range(3))
    capacity = max(a + b, d)
    return capacity, [a, capacity - b]


def reconstruct_reference(raw, track, analysis, envelope):
    values, scale = track
    gains = [Q(x * WH, scale) for x in values]
    limits = [min(analysis.cap, g + analysis.power, g - gain / (analysis.eta if gain > 0 else 1))
              for g, gain in zip(raw, gains, strict=True)]
    den = lcm(*(Q(x).denominator for x in limits))
    return envelope([int(x * den) for x in limits], analysis.ramp * den)[1], den


def candidate(reference, raw, den, floor, cap, ramp, start, stop, extra, step, envelope):
    receivers = [min(cap * den, max(e, min(g * den, e + extra * den))) if not start <= i < stop else e
                 for i, (g, e) in enumerate(zip(raw, reference, strict=True))]

    def profile(drop):
        trial = receivers.copy()
        trial[start:stop] = [max(0, e - drop * den) for e in reference[start:stop]]
        export = envelope(trial, ramp * den)[1]
        return export, sum(export)

    low, high = 0, cap // step
    left, x = profile(low)
    need(x >= floor * den, "reference export covers the service floor")
    right, y = profile(high * step)
    if y >= floor * den:
        return right, den, high * step, Q(0)
    while high - low > 1:
        mid = (high + low) // 2
        trial, energy = profile(mid * step)
        if energy >= floor * den:
            low, left, x = mid, trial, energy
        else:
            high, right, y = mid, trial, energy
    fraction = Q(x - floor * den) / (x - y)
    n, d = fraction.numerator, fraction.denominator
    return [(d - n) * a + n * b for a, b in zip(left, right, strict=True)], den * d, low * step, fraction


def problem(inputs, threshold, fixed, literal):
    plan, _, recorded, prior, proposals, _, _ = inputs
    analysis, paths = restore(recorded, prior, proposals, literal=literal)
    august = tuple(fixed["fixed_run"])
    june = tuple(threshold["reoptimized_case"])
    need(august != june and len(paths) == 100 and august in paths and june in paths, "same 100 runs with two replacements")
    start, stop = fixed["native_intervals"]
    need(0 <= start < stop <= len(paths[august][0]), "retained donor interval")
    rating = Q(threshold["witness"]["charge_AC_mW"])
    j = threshold["witness"]
    values, blend_den = blend(j["supports"], Q(j["right_mix_fraction"]))
    june_export = (values, blend_den * j["power_coordinate_scale"])
    return plan, analysis, paths, june, august, start, stop, rating, june_export


def evaluate(plan, inputs, threshold, fixed, marker):
    _, a, paths, june, august, start, stop, rating, june_export = problem(inputs, threshold, fixed, literal=False)
    unchanged = [measure(clipped(track, rating, a.eta))[0] for k, track in paths.items() if k not in (june, august)]
    june_stock, _ = measure(stock_track(a.raw[june], *june_export, rating, a.eta))
    need(all(row[3] >= 0 for row in unchanged + [june_stock]), "all 99 retained cycles close")
    raw = a.raw[august]
    nominal = clipped(paths[august], rating, a.eta)
    base, den = reconstruct_reference(raw, nominal, a, greatest)
    base_inc, base_scale = stock_track(raw, base, den, rating, a.eta)
    need(all(x * nominal[1] == y * base_scale for x, y in zip(base_inc, nominal[0], strict=True)), "stock-equivalent reference")
    baseline, where = measure(nominal)
    need(list(where[2]) == fixed["native_intervals"] and baseline[2] == Q(threshold["common_capacity_Wh"]),
         "same active August 29 stock cut")
    lower, _ = combine(unchanged)
    before, _ = combine(unchanged + [june_stock, baseline])
    target = Q(fixed["capacity_target_Wh"])
    trials = []
    selected = None
    step = plan["donor_search_step_mW"]
    for extra in plan["receiver_increases_W"]:
        wave, scale, drop, mix = candidate(base, raw, den, a.energy[august][1], a.cap, a.ramp,
                                           start, stop, extra * 1000, step, greatest)
        aug_stock, _ = measure(stock_track(raw, wave, scale, rating, a.eta))
        work, opening = combine(unchanged + [june_stock, aug_stock])
        service = (Q(sum(wave), scale) - a.energy[august][1]) / WH
        moved = (Q(sum(base[start:stop]), den) - Q(sum(wave[start:stop]), scale)) / WH
        card = {"receiver_increase_W": extra, "last_donor_decrement_mW": drop, "next_donor_mix": mix,
                "service_surplus_Wh": service, "donor_export_reduction_Wh": moved, "August_drawdown_Wh": aug_stock[2],
                "August_cycle_gain_Wh": aug_stock[3], "common_capacity_Wh": work, "opening_interval_Wh": opening}
        trials.append(card)
        if aug_stock[3] >= 0 and (selected is None or work < selected["common_capacity_Wh"]):
            selected = card | {"export_coordinate_scale": scale, "export_ticks": wave}
    return marker | {"charge_AC_mW": rating, "strings": threshold["strings"], "retained_runs": len(unchanged),
                     "June": june, "August": august, "donor_interval": [start, stop],
                     "unchanged_capacity_lower_Wh": lower, "full_prior_capacity_Wh": before,
                     "capacity_target_Wh": target, "candidates": trials, "witness": selected,
                     "attains_target": selected is not None and selected["common_capacity_Wh"] <= target,
                     "attains_fixed_roster_stock_lower": selected is not None and selected["common_capacity_Wh"] == lower}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh August retune")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned August retune method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(study, evaluate(*inputs, marker))
        print(digest(study))
        return
    need(load(first) == marker and digest(study) == args.study_sha256, "pinned August retune result")
    if args.action == "replay":
        need(study.read_bytes() == encoded(evaluate(*inputs, marker)), "byte-identical August retune replay")
        print(args.study_sha256)
    else:
        from audit_august_retune import audit
        sys.stdout.buffer.write(encoded(audit(*inputs, load(study), marker) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
