"""Capture and replay joint irradiance and thermal-path rate enclosures."""

import argparse
from fractions import Fraction as Q
from functools import cache
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
DRIFT = HERE.with_name("pv-cyprus-gamma-drift-v1")
sys.path.insert(0, str(DRIFT))
import run_drift as parent
from drift import coefficient_path, relaxation
from joint_profile import edge, minimum_path, pair_margins
from run_drift import OWNER, PROFILE, claim, digest, encode, need, read

RECEIPT = OWNER / "docs/results/2026/11-27/pv-cyprus-gamma-drift-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "joint_profile.py", "run_joint_profile.py",
          "audit_joint_profile.py", "tests/test_joint_profile.py")


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned coefficient-drift verification")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS", "accepted prior drift enclosures")
    PROFILE.earlier.check_pins(receipt["files_sha256"])
    old, scope, model, source, parent_freeze = parent.bind()
    marker = parent.admit(parent_freeze, receipt["freeze_sha256"])
    ancestor = str((DRIFT / "results/study.json").relative_to(OWNER))
    prior = parent.recorded(marker, receipt["files_sha256"][ancestor])
    need(prior["study"] == old["study"] == receipt["study"] and
         set(plan["residual_targets_W_m2"]) == set(prior["targets"]), "same registered residual targets")
    freeze = {"study": plan["study"], "before_first_gamma_profile": True, "parent_receipt_sha256": pin,
              "parent_study_sha256": receipt["files_sha256"][ancestor],
              "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return plan, scope, model, source, prior, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned gamma-profile method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    need(read(OUT / "first-attempt.json") == marker, "original gamma-profile attempt")
    path = OUT / "study.json"
    need(digest(path) == pin, "externally pinned gamma-profile outcome")
    return read(path)


def pair_bound(plan, data, domain, target, cap, lower, upper):
    def exclude(rate):
        for index, pair in enumerate(plan["opposing_transfers"]):
            first, second = pair
            need(first[1] // 2 == second[2] // 2 and first[2] // 2 == second[1] // 2,
                 "opposite clock transfers")
            outbound, returning = (edge(data[name][1], i, j, domain, rate) for name, i, j in pair)
            margins = pair_margins(outbound, returning, cap, target)
            if min(margins) > 0:
                return {"pair_index": index, "drift_per_K": rate, "cap_endpoint_margins_W_m2": margins}
        return None

    excluded = exclude(lower)
    need(excluded and exclude(upper) is None, "opposing transfers bracket a strict exclusion")
    while upper - lower > Q(plan["pair_bisection_tolerance"]):
        mid = (lower + upper) / 2
        check = exclude(mid)
        if check:
            lower, excluded = mid, check
        else:
            upper = mid
    return excluded, upper


def refine(plan, scope, model, source, prior, pin):
    domain = tuple(map(Q, scope["gamma_range_per_K"]))
    cap = Q(scope["bias_cap_W_m2"])
    floor, err = (Q(source[0][key]) for key in ("minimum_adjusted_irradiance_W_m2", "power_halfwidth_W"))
    rounds = model["maximum_constraint_rounds"]
    support = list(range(len(model["clock_labels"])))
    data = parent.transfers(model, source, domain)
    physical = parent.parent.observations(model, source)
    desired = Q(plan["desired_enclosure_width"])

    @cache
    def fit_relaxed(rate):
        episodes = [(name, role, relaxation(name, record, domain, rate, floor))
                    for name, (role, record) in data.items()]
        return PROFILE.fit(model, episodes, support, cap, "joint")

    def fit_fixed_paths(paths):
        episodes = []
        for name, (role, (light, warm, cool, _)) in data.items():
            _, _, _, power, distance = physical[name]
            boxes = [(1 + g * w, 1 + g * c) for g, w, c in zip(paths[name], warm, cool, strict=True)]
            rows = PROFILE.sample_constraints(name, light, power, boxes, distance, err, floor)
            episodes.append((name, role, rows))
        return PROFILE.fit(model, episodes, support, cap, "joint")

    results = {}
    for label in plan["residual_targets_W_m2"]:
        target = Q(label)
        earlier = prior["targets"][label]
        old_low, old_high = map(Q, earlier["drift_enclosure_per_K_per_15_min"])
        excluded, pair_boundary = pair_bound(plan, data, domain, target, cap, old_low, old_high)
        lower = excluded["drift_per_K"]
        old = earlier["upper_witness"]
        old_profile = list(map(Q, old["profile_W_m2"]))
        old_paths = {name: list(map(Q, path)) for name, path in old["coefficient_paths_per_K"].items()}
        trials = []
        best = None

        def try_profile(label, profile, seeds):
            nonlocal best
            paths = {name: minimum_path(record, domain, profile, target, floor, seeds[name], rounds)
                     for name, (_, record) in data.items()}
            rate = max(abs(a - b) for path in paths.values() for a, b in pairwise(path))
            need(lower < rate <= old_high, "fixed-profile result within inherited proof bounds")
            trials.append({"method": label, "attained_drift_per_K": rate})
            if best is None or rate < best[0]:
                best = rate, profile, paths
                return True
            return False

        try_profile("inherited profile", old_profile, old_paths)
        probe_high = best[0]
        for fraction in map(Q, plan["relaxed_profile_probe_fractions"]):
            if best[0] - lower <= desired:
                break
            probe = pair_boundary + fraction * (probe_high - pair_boundary)
            fit = fit_relaxed(probe)
            attempt = {"method": "relaxed profile candidate", "probe_drift_per_K": probe}
            if fit["minimum_residual_W_m2"] > target:
                trials.append(attempt | {"attained_drift_per_K": None, "check": "relaxed residual exceeds target"})
                continue
            profile = fit["profile_W_m2"]
            seeds = {}
            for name, (_, record) in data.items():
                path = coefficient_path(record, domain, best[0], profile, target, floor, rounds)
                if path is None:
                    trials.append(attempt | {"attained_drift_per_K": None, "check": "profile misses incumbent cap"})
                    break
                seeds[name] = path
            else:
                try_profile("relaxed profile realized", profile, seeds)
                trials[-1]["probe_drift_per_K"] = probe

        for _ in range(plan["maximum_alternations"]):
            if best[0] - lower <= desired:
                break
            fit = fit_fixed_paths(best[2])
            need(fit["minimum_residual_W_m2"] <= target, "fixed paths preserve the registered residual")
            if not try_profile("profile refit at fixed coefficient paths", fit["profile_W_m2"], best[2]):
                break

        upper, profile, paths = best
        results[label] = {"parent_enclosure_per_K_per_15_min": [old_low, old_high],
                          "drift_enclosure_per_K_per_15_min": [lower, upper],
                          "pair_exclusion": excluded, "pair_first_not_excluded_per_K": pair_boundary,
                          "trials": trials, "within_desired_width": upper - lower <= desired,
                          "upper_witness": {"profile_W_m2": profile, "coefficient_paths_per_K": paths}}
    return {"study": plan["study"], "freeze_sha256": pin, "episodes": len(data),
            "coefficient_domain_per_K": domain, "profile_cap_W_m2": cap, "targets": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    *inputs, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh gamma-profile version")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = refine(*inputs, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical gamma-profile replay")
    print(digest(path))


if __name__ == "__main__":
    main()
