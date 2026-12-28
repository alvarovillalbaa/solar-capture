"""Independently check excluded thermal rates and attained paths."""

import argparse
from fractions import Fraction as Q
from itertools import combinations, pairwise

from run_drift import admit, bind, encode, need, recorded
from audit_band import feasible_assignment, match_dual, observed, via_path_length


def allowed_vertices(low, high, movement):
    lines = [(-1, 0, -low), (1, 0, high), (0, -1, -low), (0, 1, high),
             (1, -1, movement), (-1, 1, movement)]
    points = set()
    for (a, b, limit), (c, d, other) in combinations(lines, 2):
        det = a * d - b * c
        if det:
            x, y = (d * limit - b * other) / det, (a * other - c * limit) / det
            if all(p * x + q * y <= cap for p, q, cap in lines):
                points.add((x, y))
    return points


def factors_at_rate(warm, cool, ratios, domain, rate):
    corners = [allowed_vertices(*domain, i * rate) for i in range(len(warm))]
    return [[min(scale * (1 + warm[i // 2] * x) / (1 + cool[j // 2] * y)
                 for x, y in corners[abs(i // 2 - j // 2)])
             for j, scale in enumerate(row)] for i, row in enumerate(ratios)]


def audit(plan, scope, model, source, outcome, pin):
    params = source[0]
    dt, err, step, floor = (Q(params[k]) for k in ("temperature_halfwidth_K", "power_halfwidth_W",
                                                 "maximum_scale_step_fraction", "minimum_adjusted_irradiance_W_m2"))
    domain = tuple(map(Q, scope["gamma_range_per_K"]))
    cap = Q(scope["bias_cap_W_m2"])
    target_caps = plan["residual_targets_W_m2"]
    data = {}
    for name, role, rows in observed(model, source):
        light = [p[1] for p in rows]
        cool = [p[2] - 25 - dt for p in rows]
        warm = [p[2] - 25 + dt for p in rows]
        need(all(1 + d * g > 0 for pair in zip(cool, warm, strict=True) for d in pair for g in domain),
             "positive independently observed thermal factors")
        power = [p for row in rows for p in row[3]]
        distance = via_path_length(power, err, step)
        ratios = [[(b - err) / (a + err) / d for b, d in zip(power, line, strict=True)]
                  for a, line in zip(power, distance, strict=True)]
        need(all(z > 0 for line in ratios for z in line), "positive independently reconstructed ratios")
        data[name] = role, light, warm, cool, power, distance, ratios
    need(outcome["study"] == plan["study"] and outcome["freeze_sha256"] == pin
         and tuple(map(Q, outcome["coefficient_domain_per_K"])) == domain
         and len(data) == outcome["episodes"] == 48 and Q(outcome["profile_cap_W_m2"]) == cap
         and set(outcome["targets"]) == set(target_caps), "same measured episodes and drift reports")
    count = {}
    exclusions = min_ranges = episode_witnesses = 0
    support = list(range(len(model["clock_labels"])))
    ceiling = Q(model["constructive_residual_ceiling_W_m2"])
    for label in target_caps:
        box = outcome["targets"][label]
        minimum, upper = map(Q, box["drift_enclosure_per_K_per_15_min"])
        target = Q(label)
        need(0 <= minimum <= upper <= domain[1] - domain[0] and box["zero_drift_feasible"] is (upper == 0)
             and box["within_resolution"] is (upper - minimum <= Q(plan["rate_resolution_per_K_per_15_min"])),
             "declared interval and resolution")
        excluded = box["excluded_lower_fit"]
        if excluded is not None:
            residual = Q(excluded["minimum_residual_W_m2"])
            need(upper > minimum and residual > target, "strictly excluded lower endpoint")
            groups = {}
            for name, (role, light, warm, cool, power, distance, ratios) in data.items():
                factors = factors_at_rate(warm, cool, ratios, domain, minimum)
                groups[name] = role, light, None, power, distance, factors
                min_ranges += sum(len(row) for row in factors)
            match_dual(excluded, groups, floor, ceiling, support, cap, residual)
            exclusions += 1
        else:
            need(minimum == 0, "nonnegative unconditional rate floor")
        witness = box["upper_witness"]
        profile = list(map(Q, witness["profile_W_m2"]))
        paths = witness["coefficient_paths_per_K"]
        need(len(profile) == len(support) and all(abs(x) <= cap for x in profile)
             and set(paths) == set(data), "one bounded irradiance profile for all episodes")
        for name, (role, light, warm, cool, power, distance, ratios) in data.items():
            gamma = list(map(Q, paths[name]))
            need(len(gamma) == len(light) and all(domain[0] <= g <= domain[1] for g in gamma)
                 and all(abs(x - y) <= upper for x, y in pairwise(gamma)), "literal coefficient path within drift cap")
            temperatures = [(1 + g * w, 1 + g * c) for g, w, c in zip(gamma, warm, cool, strict=True)]
            feasible_assignment((role, light, temperatures, power, distance, None), profile, target, err, step, floor)
            episode_witnesses += 1
        count[label] = [minimum, upper]
    return {"status": "PASS", "archived_episodes": len(data), "independent_minimum_transfer_checks": min_ranges,
            "strict_lower_exclusions": exclusions, "literal_episode_witnesses": episode_witnesses,
            "drift_enclosures": count}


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
