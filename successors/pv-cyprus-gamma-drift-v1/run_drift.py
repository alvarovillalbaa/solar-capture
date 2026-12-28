"""Freeze and replay the within-episode thermal rate enclosures."""

import argparse
from fractions import Fraction as Q
from functools import cache
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BAND = HERE.with_name("pv-cyprus-gamma-band-v1")
sys.path.insert(0, str(BAND))
import run_band as parent
from run_band import OWNER, PROFILE, claim, digest, encode, need, read
from drift import coefficient_path, relaxation

RECEIPT = OWNER / "docs/results/2026/11-27/pv-cyprus-gamma-band-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "drift.py", "run_drift.py", "audit_drift.py", "tests/test_drift.py")


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned coefficient-band verification")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS", "accepted prior coefficient bands")
    PROFILE.earlier.check_pins(receipt["files_sha256"])
    old, scope, model, source, _, _, parent_freeze = parent.bind()
    marker = parent.admit(parent_freeze, receipt["freeze_sha256"])
    ancestor_path = str((BAND / "results/study.json").relative_to(OWNER))
    prior = parent.recorded(marker, receipt["files_sha256"][ancestor_path])
    need(prior["study"] == old["study"] == receipt["study"]
         and set(plan["residual_targets_W_m2"]) <= set(prior["minimum_bands"]), "same registered residual targets")
    freeze = {"study": plan["study"], "before_first_coefficient_drift": True, "parent_receipt_sha256": pin,
              "parent_study_sha256": receipt["files_sha256"][ancestor_path],
              "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return plan, scope, model, source, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned coefficient-drift method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    need(read(OUT / "first-attempt.json") == marker, "original coefficient-drift attempt")
    path = OUT / "study.json"
    need(digest(path) == pin, "externally pinned coefficient-drift outcome")
    return read(path)


def transfers(model, source, domain):
    dt, dp = (Q(source[0][k]) for k in ("temperature_halfwidth_K", "power_halfwidth_W"))
    records = {}
    for name, (role, light, temperatures, powers, paths) in parent.observations(model, source).items():
        cool = [t - 25 - dt for t in temperatures]
        warm = [c + 2 * dt for c in cool]
        need(all(c <= w and min(1 + g * w for g in domain) > 0 for c, w in zip(cool, warm, strict=True))
             and domain[1] < 0, "positive thermal factors throughout the admitted domain")
        ratios = [[(b - dp) / ((a + dp) * s) for b, s in zip(powers, row, strict=True)]
                  for a, row in zip(powers, paths, strict=True)]
        need(all(x > 0 for row in ratios for x in row), "positive electrical transfer ratios")
        records[name] = role, (light, warm, cool, ratios)
    return records


def calculate(plan, scope, model, source, pin):
    domain = tuple(map(Q, scope["gamma_range_per_K"]))
    cap = Q(scope["bias_cap_W_m2"])
    floor = Q(source[0]["minimum_adjusted_irradiance_W_m2"])
    data = transfers(model, source, domain)
    widest = domain[1] - domain[0]
    resolution = Q(plan["rate_resolution_per_K_per_15_min"])

    @cache
    def fit(drift):
        episodes = [(name, role, relaxation(name, data, domain, drift, floor)) for name, (role, data) in data.items()]
        return PROFILE.fit(model, episodes, list(range(6)), cap, "joint")

    def realize(drift, target):
        profile = fit(drift)["profile_W_m2"]
        paths = {}
        for name, (_, record) in data.items():
            path = coefficient_path(record, domain, drift, profile, target, floor, model["maximum_constraint_rounds"])
            if path is None:
                return None
            paths[name] = path
        return {"profile_W_m2": profile, "coefficient_paths_per_K": paths}

    results = {}
    for label in plan["residual_targets_W_m2"]:
        target = Q(label)
        lower, limit = Q(0), widest
        excluded = fit(lower) if fit(lower)["minimum_residual_W_m2"] > target else None
        need(fit(limit)["minimum_residual_W_m2"] <= target, "wider frozen support can meet target")
        if excluded is not None:
            while limit - lower > resolution:
                mid = (lower + limit) / 2
                card = fit(mid)
                if card["minimum_residual_W_m2"] > target:
                    lower, excluded = mid, card
                else:
                    limit = mid
        else:
            limit = Q(0)
        feasible = realize(limit, target)
        if feasible is not None:
            upper = limit
        else:
            upper = widest
            feasible = realize(upper, target)
            need(feasible is not None, "fully variable constructive path")
            failed_profile = limit
            for _ in range(plan["maximum_constructive_probes"]):
                if upper - failed_profile <= resolution:
                    break
                mid = (upper + failed_profile) / 2
                card = realize(mid, target)
                if card is None:
                    failed_profile = mid
                else:
                    upper, feasible = mid, card
        results[label] = {"drift_enclosure_per_K_per_15_min": [lower, upper], "excluded_lower_fit": excluded,
                          "upper_witness": feasible, "within_resolution": upper - lower <= resolution,
                          "zero_drift_feasible": upper == 0}
    return {"study": plan["study"], "freeze_sha256": pin, "episodes": len(data),
            "coefficient_domain_per_K": domain, "profile_cap_W_m2": cap, "targets": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    *data, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh coefficient-drift version")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = calculate(*data, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical coefficient-drift replay")
    print(digest(path))


if __name__ == "__main__":
    main()
