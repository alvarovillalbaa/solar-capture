"""Freeze and replay the linked-temperature construction on the Cyprus archive."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.with_name("pv-cyprus-gamma-profile-v1")
sys.path.insert(0, str(PARENT))
import run_joint_profile as parent
from run_joint_profile import OWNER, PROFILE, claim, digest, encode, need, read
from drift import coefficient_path
from joint_profile import edge
from linked_thermal import linked_minimum, path_fits

RECEIPT = OWNER / "docs/results/2026/11-27/pv-cyprus-gamma-profile-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "linked_thermal.py", "run_linked.py", "audit_linked.py",
          "tests/test_linked.py", "deviation.md")


def bind():
    plan = read(HERE / "protocol.json")
    PROFILE.earlier.check_pins(plan["failed_attempt_files_sha256"])
    pin = plan["parent_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned gamma-profile verification")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS", "accepted prior gamma-profile enclosures")
    PROFILE.earlier.check_pins(receipt["files_sha256"])
    old, scope, model, source, _, parent_freeze = parent.bind()
    ancestor = str((PARENT / "results/study.json").relative_to(OWNER))
    marker = parent.admit(parent_freeze, receipt["freeze_sha256"])
    prior = parent.recorded(marker, receipt["files_sha256"][ancestor])
    need(prior["study"] == old["study"] == receipt["study"] and
         set(plan["residual_targets_W_m2"]) == set(prior["targets"]), "same registered residual targets")
    freeze = {"study": plan["study"], "before_first_linked_thermal": True, "parent_receipt_sha256": pin,
              "parent_study_sha256": receipt["files_sha256"][ancestor],
              "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return plan, scope, model, source, prior, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned linked-thermal method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    need(read(OUT / "first-attempt.json") == marker, "original linked-thermal attempt")
    path = OUT / "study.json"
    need(digest(path) == pin, "externally pinned linked-thermal outcome")
    return read(path)


def candidates(plan, data, domain, cap, old, rate, target, floor):
    (june, src, first), (same, source, second) = plan["linked_transfers"]
    aug, rev_start, rev_end = plan["opposing_transfer"]
    u, v, w = src // 2, first // 2, second // 2
    need(june == same and src == source and w < v < u and rev_start // 2 == v and rev_end // 2 == u,
         "registered common source and opposing clock transfer")
    record = data[june][1]
    light, warm, cool, ratios = record
    forward, x, y = edge(record, src, first, domain, rate)
    returning, z, end = edge(data[aug][1], rev_start, rev_end, domain, rate)
    source_light = max(floor, x + old[u] - target)
    lower = max(-cap, forward * source_light - y - target)
    upper = min(cap, (end + old[u] + target) / returning - z + target)
    if lower > upper:
        return
    controls = (u - v, cool[v], light[v] + target, ratios[src][first] * source_light)
    other = (u - w, cool[w], light[w] + target, ratios[src][second] * source_light)
    for fraction in map(Q, plan["corridor_fractions"]):
        b = lower + fraction * (upper - lower)
        result = linked_minimum(domain, rate, warm[u], controls, other, b)
        if result is None:
            continue
        required, gamma = result
        if required <= cap:
            profile = old.copy()
            profile[w], profile[v] = max(old[w], required), b
            yield profile, {"corridor_W_m2": [lower, upper], "corridor_fraction": fraction,
                            "linked_source_coefficient_per_K": gamma, "required_early_correction_W_m2": required}


def envelope(plan, scope, model, source, prior, pin):
    domain = tuple(map(Q, scope["gamma_range_per_K"]))
    cap = Q(scope["bias_cap_W_m2"])
    floor = Q(source[0]["minimum_adjusted_irradiance_W_m2"])
    data = parent.parent.transfers(model, source, domain)
    priority = [plan["linked_transfers"][0][0], plan["opposing_transfer"][0]]
    order = [*priority, *(name for name in data if name not in priority)]
    desired = Q(plan["desired_width_per_K_per_15_min"])
    tolerance = Q(plan["search_width_per_K_per_15_min"])
    results = {}
    for label in plan["residual_targets_W_m2"]:
        target = Q(label)
        earlier = prior["targets"][label]
        low, old_high = map(Q, earlier["drift_enclosure_per_K_per_15_min"])
        old = earlier["upper_witness"]
        original_profile = list(map(Q, old["profile_W_m2"]))
        original_paths = {name: list(map(Q, path)) for name, path in old["coefficient_paths_per_K"].items()}
        trials = []
        upper = old_high
        witness = old

        def probe(rate):
            nonlocal upper, witness
            trial = {"proposed_drift_per_K": rate, "profiles": []}
            trials.append(trial)
            for profile, construction in candidates(plan, data, domain, cap, original_profile, rate, target, floor):
                outcome = {"corridor_fraction": construction["corridor_fraction"]}
                trial["profiles"].append(outcome)
                paths = {}
                for name in order:
                    record = data[name][1]
                    seed = original_paths[name]
                    if all(abs(a - b) <= rate for a, b in pairwise(seed)) and path_fits(record, profile, target, floor, seed):
                        paths[name] = seed
                    else:
                        path = coefficient_path(record, domain, rate, profile, target, floor,
                                                model["maximum_constraint_rounds"])
                        if path is None:
                            outcome["first_uncovered_episode"] = name
                            break
                        paths[name] = path
                else:
                    attained = max(abs(a - b) for path in paths.values() for a, b in pairwise(path))
                    need(low < attained <= rate and attained < upper, "witness narrows the inherited enclosure")
                    outcome["attained_drift_per_K"] = attained
                    upper = attained
                    witness = {"profile_W_m2": profile, "coefficient_paths_per_K": paths,
                               "construction": construction | {"proposed_drift_per_K": rate}}
                    return True
            return False

        missed = low
        if low + desired < upper and not probe(low + desired):
            missed = low + desired
        for _ in range(plan["maximum_bisections"]):
            if upper - missed <= tolerance:
                break
            rate = (missed + upper) / 2
            if not probe(rate):
                missed = rate
        results[label] = {"parent_enclosure_per_K_per_15_min": [low, old_high],
                          "drift_enclosure_per_K_per_15_min": [low, upper], "upper_witness": witness,
                          "trials": trials, "within_desired_width": upper - low <= desired}
    return {"study": plan["study"], "freeze_sha256": pin, "episodes": len(data), "profile_cap_W_m2": cap,
            "coefficient_domain_per_K": domain, "targets": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    *inputs, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh linked-thermal version")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = envelope(*inputs, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical linked-thermal replay")
    print(digest(path))


if __name__ == "__main__":
    main()
