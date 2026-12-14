"""Check the strict pair exclusions and full physical witnesses independently."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise

from run_joint_profile import admit, bind, encode, need, recorded
from audit_drift import allowed_vertices, feasible_assignment, observed, via_path_length


def audit(plan, scope, model, source, prior, outcome, pin):
    dt, err, step, floor = (Q(source[0][key]) for key in (
        "temperature_halfwidth_K", "power_halfwidth_W", "maximum_scale_step_fraction",
        "minimum_adjusted_irradiance_W_m2"))
    domain = tuple(map(Q, scope["gamma_range_per_K"]))
    cap = Q(scope["bias_cap_W_m2"])
    data = {}
    for name, role, rows in observed(model, source):
        light = [row[1] for row in rows]
        warm = [row[2] - 25 + dt for row in rows]
        cool = [row[2] - 25 - dt for row in rows]
        need(all(1 + g * t > 0 for t in warm + cool for g in domain), "positive independently observed factors")
        power = [p for row in rows for p in row[3]]
        data[name] = role, light, warm, cool, power, via_path_length(power, err, step)

    def transfer(spec, rate):
        name, i, j = spec
        _, light, warm, cool, power, distance = data[name]
        n, m = i // 2, j // 2
        vertices = allowed_vertices(*domain, abs(n - m) * rate)
        factor = min((1 + warm[n] * x) / (1 + cool[m] * y) for x, y in vertices)
        scale = (power[j] - err) / ((power[i] + err) * distance[i][j])
        need(scale > 0, "positive independently reconstructed transfer")
        return n, m, light[n], light[m], factor * scale

    def margins(pair, rate, target):
        u, v, x, y, a = transfer(pair[0], rate)
        m, n, z, w, b = transfer(pair[1], rate)
        need(u == n and v == m and u != v, "opposite distinct clock transfers")
        results = []
        for shift in (-cap, cap):
            june_lower = a * (x + shift - target) - (y + target)
            august_upper = (w + shift + target) / b - (z - target)
            results.append((june_lower - august_upper) * b)
        return results

    targets = plan["residual_targets_W_m2"]
    need(outcome["study"] == plan["study"] and outcome["freeze_sha256"] == pin
         and tuple(map(Q, outcome["coefficient_domain_per_K"])) == domain
         and outcome["episodes"] == len(data) == 48 and Q(outcome["profile_cap_W_m2"]) == cap
         and set(outcome["targets"]) == set(targets), "same archive and bound targets")
    pairs = plan["opposing_transfers"]
    results = {}
    witness_count = 0
    for label in targets:
        target = Q(label)
        card = outcome["targets"][label]
        previous = prior["targets"][label]["drift_enclosure_per_K_per_15_min"]
        low, high = map(Q, card["drift_enclosure_per_K_per_15_min"])
        boundary = Q(card["pair_first_not_excluded_per_K"])
        need(card["parent_enclosure_per_K_per_15_min"] == previous and Q(previous[0]) <= low < high <= Q(previous[1])
             and low < boundary <= Q(previous[1]) and boundary - low <= Q(plan["pair_bisection_tolerance"])
             and card["within_desired_width"] is (high - low <= Q(plan["desired_enclosure_width"])),
             "refined endpoints inside prior proof bounds")
        certificate = card["pair_exclusion"]
        index = certificate["pair_index"]
        need(type(index) is int and 0 <= index < len(pairs) and Q(certificate["drift_per_K"]) == low,
             "registered opposing pair and excluded rate")
        checks = margins(pairs[index], low, target)
        need(checks == list(map(Q, certificate["cap_endpoint_margins_W_m2"])) and min(checks) > 0,
             "strict opposing transfer exclusion at both cap endpoints")
        need(all(min(margins(pair, boundary, target)) <= 0 for pair in pairs),
             "test pairs cease to exclude at the upper bisection endpoint")

        witness = card["upper_witness"]
        profile = list(map(Q, witness["profile_W_m2"]))
        paths = witness["coefficient_paths_per_K"]
        need(len(profile) == len(model["clock_labels"]) and all(abs(x) <= cap for x in profile)
             and set(paths) == set(data), "one shared profile covers every episode")
        attained = Q(0)
        for name, (role, light, warm, cool, power, distance) in data.items():
            path = list(map(Q, paths[name]))
            need(len(path) == len(light) and all(domain[0] <= g <= domain[1] for g in path),
                 "literal coefficient path is in the registered domain")
            attained = max(attained, *(abs(a - b) for a, b in pairwise(path)))
            factors = [(1 + g * w, 1 + g * c) for g, w, c in zip(path, warm, cool, strict=True)]
            feasible_assignment((role, light, factors, power, distance, None), profile, target, err, step, floor)
            witness_count += 1
        need(attained == high, "reported drift cap equals the largest witnessed step")
        results[label] = [low, high]
    return {"status": "PASS", "archived_episodes": len(data), "strict_pair_exclusions": len(results),
            "literal_episode_witnesses": witness_count, "drift_enclosures": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    *inputs, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    study = recorded(marker, args.study_sha256)
    report = audit(*inputs, study, args.freeze_sha256)
    print(encode(report | {"study_sha256": args.study_sha256}).decode(), end="")
