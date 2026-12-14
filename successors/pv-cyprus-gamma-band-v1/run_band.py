"""Capture the exact common coefficient and the minimum variation bounds."""

import argparse
from fractions import Fraction as Q
from functools import cache
from pathlib import Path
import sys

from pair_margin import Transfer, certificate, positive_everywhere

HERE = Path(__file__).resolve().parent
SHARED = HERE.with_name("pv-cyprus-shared-gamma-v1")
sys.path.insert(0, str(SHARED))
import run_shared as parent
from run_shared import claim, digest, encode, need, read

PROFILE = parent.predecessor
OWNER = PROFILE.OWNER
RECEIPT = OWNER / "docs/results/2026/11-27/pv-cyprus-clock-profile-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "pair_margin.py", "run_band.py", "audit_band.py", "tests/test_band.py")


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned Cyprus profile receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS", "accepted coefficient lineage")
    PROFILE.earlier.check_pins(receipt["files_sha256"])
    scope = read(SHARED / "protocol.json")
    shared_pin = receipt["files_sha256"][str((SHARED / "freeze.json").relative_to(OWNER))]
    parent.pinned(scope, shared_pin)
    need(parent.ATTEMPT.read_bytes() == encode(parent.marker(shared_pin)), "exclusive prior capture")
    original = read(parent.OUT)
    model, source, profile = parent.bind(scope)
    need(receipt["studies"] == [model["study"], scope["study"]]
         and original["freeze_sha256"] == shared_pin and original["status"] == "target_excluded"
         and scope["target_residual_W_m2"] in plan["registered_targets_W_m2"]
         and list(map(Q, scope["gamma_range_per_K"])) == list(map(Q, source[0]["gamma_arms_per_K"]["samplewise"])),
         "matched joint model, thermal support and target")
    frozen = {"study": plan["study"], "before_first_gamma_band": True, "parent_receipt_sha256": pin,
              "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return plan, scope, model, source, profile, original, frozen


def admit(frozen, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == frozen, "externally pinned coefficient-band method")
    return {"study": frozen["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    need(read(OUT / "first-attempt.json") == marker, "original band attempt")
    need(digest(path) == pin, "externally pinned band outcome")
    return read(path)


def observations(model, source):
    dp, step = (Q(source[0][key]) for key in ("power_halfwidth_W", "maximum_scale_step_fraction"))
    locations = {}
    for name, role, samples in PROFILE.from_records(model, source):
        powers = [sample.powers for sample in samples]
        paths = PROFILE.graph_closure(powers, dp, step)
        need(paths is not None, "admitted electrical graph")
        locations[name] = (role, [s.g for s in samples], [s.t for s in samples],
                           [v for row in powers for v in row], paths)
    need(len(locations) == 48, "all parent episodes")
    return locations


def transfer(key, data, temperature_width, power_width, domain):
    name, i, j = key
    _, light, t, power, paths = data[name]
    u, v = i // 2, j // 2
    warm, cool = t[u] - 25 + temperature_width, t[v] - 25 - temperature_width
    need(t[u] - 25 - temperature_width > 0 and cool > 0 and domain[1] < 0
         and all(1 + domain[0] * s > 0 for s in (warm, cool)), "positive thermal deltas and factors")
    ratio = (power[j] - power_width) / ((power[i] + power_width) * paths[i][j])
    need(ratio > 0, "positive recorded transfer ratio")
    return Transfer(ratio, warm, cool, light[u], light[v])


def necessary_width(pairs, domain, cap, target, tolerance):
    def exclusion(w):
        for index in range(len(pairs)):
            proof = certificate(pairs, index, domain, w, cap, target)
            if positive_everywhere(proof):
                return proof
        return None

    lo, hi = Q(0), domain[1] - domain[0]
    excluded = exclusion(lo)
    need(excluded is not None and exclusion(hi) is None, "registered width endpoints")
    while hi - lo > tolerance / 2:
        w = (lo + hi) / 2
        proof = exclusion(w)
        if proof is not None:
            lo, excluded = w, proof
        else:
            hi = w
    return lo, hi, excluded


def construct_hi(fit, first, full, target, tolerance, expansion_cap):
    width, step = first, tolerance / 2
    for _ in range(expansion_cap + 1):
        result = fit(width)
        if result["minimum_residual_W_m2"] <= target:
            return width, result
        width = min(full, width + step)
        step *= 2
    result = fit(full)
    need(result["minimum_residual_W_m2"] <= target, "inherited full-width feasibility")
    return full, result


def calculate(plan, scope, model, source, old, pin):
    domain = tuple(map(Q, scope["gamma_range_per_K"]))
    cap = Q(scope["bias_cap_W_m2"])
    floor = Q(source[0]["minimum_adjusted_irradiance_W_m2"])
    dp, kt = (Q(source[0][key]) for key in ("power_halfwidth_W", "temperature_halfwidth_K"))
    data = observations(model, source)
    pairs = []
    for first, second in plan["opposing_pairs"]:
        need(data[first[0]][0] == "june" and data[second[0]][0] == "august"
             and [i // 2 for i in first[1:] + second[1:]] == [3, 1, 1, 3],
             "opposing June and August clock transfers")
        pairs.append(tuple(transfer(key, data, kt, dp, domain) for key in (first, second)))

    @cache
    def fit(width):
        episodes = []
        for name, (role, g, t, powers, paths) in data.items():
            thermal = PROFILE.temperature_boxes(t, [domain[0], domain[0] + width], kt)
            episodes.append((name, role, PROFILE.sample_constraints(name, g, powers, thermal, paths, dp, floor)))
        return PROFILE.fit(model, episodes, list(range(6)), cap, "joint")

    fixed = next(row["fit"] for row in old["fixed_gamma_fits"] if Q(row["gamma_per_K"]) == domain[0])
    value = Q(fixed["minimum_residual_W_m2"])
    common = certificate(pairs, 0, domain, Q(0), cap, value)
    margins = [v for endpoint in common["cap_endpoints"] for _, v in endpoint["extremum_candidates"]]
    need(min(margins) == 0 and all(v > 0 for endpoint in common["cap_endpoints"]
                                  for x, v in endpoint["extremum_candidates"] if x > domain[0])
         and Q(fixed["profile_W_m2"][3]) == cap, "exact unique common-coefficient optimum")
    tolerance = Q(plan["band_width_tolerance_per_K"])
    widths = {}
    for target in plan["registered_targets_W_m2"]:
        residual = Q(target)
        lo, first, omitted = necessary_width(pairs, domain, cap, residual, tolerance)
        hi, verified = construct_hi(fit, first, domain[1] - domain[0], residual, tolerance,
                                    plan["maximum_constructive_expansions"])
        widths[target] = {"minimum_width_enclosure_per_K": [lo, hi], "excluded_width_proof": omitted,
                          "feasible_band_per_K": [domain[0], domain[0] + hi], "upper_fit": verified,
                          "within_tolerance": hi - lo <= tolerance}
    return {"study": plan["study"], "freeze_sha256": pin, "episode_count": len(data),
            "common_fit": {"unique_gamma_per_K": domain[0], "minimum_residual_W_m2": value, "global_proof": common},
            "minimum_bands": widths}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, scope, model, source, _, old, frozen = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh coefficient band version")
        claim(FREEZE, frozen)
        print(digest(FREEZE))
        return
    marker = admit(frozen, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = calculate(plan, scope, model, source, old, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical band replay")
    print(digest(path))


if __name__ == "__main__":
    main()
