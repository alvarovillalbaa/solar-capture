"""Independently check the linked construction and every physical witness."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise

from run_linked import admit, bind, encode, need, recorded
from audit_drift import allowed_vertices, feasible_assignment, observed, via_path_length


def audit(plan, scope, model, source, prior, outcome, pin):
    temperature_error, err, gain, floor = (Q(source[0][key]) for key in (
        "temperature_halfwidth_K", "power_halfwidth_W", "maximum_scale_step_fraction",
        "minimum_adjusted_irradiance_W_m2"))
    domain = tuple(map(Q, scope["gamma_range_per_K"]))
    cap = Q(scope["bias_cap_W_m2"])
    records = {}
    for name, role, rows in observed(model, source):
        light = [row[1] for row in rows]
        warm = [row[2] - 25 + temperature_error for row in rows]
        cool = [row[2] - 25 - temperature_error for row in rows]
        need(all(1 + t * g > 0 for t in warm + cool for g in domain), "positive physical thermal domains")
        power = [p for row in rows for p in row[3]]
        records[name] = role, light, warm, cool, power, via_path_length(power, err, gain)

    def transfer(spec):
        name, i, j = spec
        _, light, warm, cool, power, distances = records[name]
        u, v = i // 2, j // 2
        k = (power[j] - err) / ((power[i] + err) * distances[i][j])
        need(k > 0, "positive archived electrical transfer")
        return u, v, light[u], light[v], warm[u], cool[v], k

    def best_ratio(rate, spec):
        u, v, _, _, warm, cool, k = transfer(spec)
        return min(k * (1 + warm * x) / (1 + cool * y)
                   for x, y in allowed_vertices(*domain, abs(u - v) * rate))

    def verify_construction(profile, old, target, construction, upper):
        control, other = plan["linked_transfers"]
        opposite = plan["opposing_transfer"]
        u, v, start, end, warm, cool, factor = transfer(control)
        origin, w, _, last, _, cool2, factor2 = transfer(other)
        a, b, rev_start, rev_end, *_ = transfer(opposite)
        need(u == origin == b and v == a and w < v < u and cool > 0 and cool2 > 0,
             "registered shared source and reverse transfer clocks")
        rate = Q(construction["proposed_drift_per_K"])
        gamma = Q(construction["linked_source_coefficient_per_K"])
        frac = Q(construction["corridor_fraction"])
        need(domain[0] <= gamma <= domain[1] and upper <= rate, "linked source coefficient domain and trial cap")
        light = max(floor, start + old[u] - target)
        corridor = [max(-cap, light * best_ratio(rate, control) - end - target),
                    min(cap, (rev_end + old[u] + target) / best_ratio(rate, opposite) - rev_start + target)]
        need(list(map(Q, construction["corridor_W_m2"])) == corridor and corridor[0] <= corridor[1]
             and frac in set(map(Q, plan["corridor_fractions"]))
             and profile[v] == (1 - frac) * corridor[0] + frac * corridor[1], "exact opposing-transfer corridor")
        first_receiver = min(domain[1], gamma + (u - v) * rate)
        second_receiver = min(domain[1], gamma + (u - w) * rate)
        required = light * factor2 * (1 + warm * gamma) / (1 + cool2 * second_receiver) - last - target
        need((end + target + profile[v]) * (1 + cool * first_receiver) >= light * factor * (1 + warm * gamma)
             and required == Q(construction["required_early_correction_W_m2"]) and profile[w] == max(old[w], required),
             "single linked source satisfies both June transfers")
        need(all(value == old[i] for i, value in enumerate(profile) if i not in (v, w)),
             "four other clock corrections match the inherited profile")

    targets = plan["residual_targets_W_m2"]
    need(outcome["study"] == plan["study"] and outcome["freeze_sha256"] == pin
         and tuple(map(Q, outcome["coefficient_domain_per_K"])) == domain
         and outcome["episodes"] == len(records) == 48 and Q(outcome["profile_cap_W_m2"]) == cap
         and set(outcome["targets"]) == set(targets), "complete archived episodes and registered targets")
    trials = constructions = witnesses = 0
    intervals = {}
    for label in targets:
        target = Q(label)
        earlier, card = prior["targets"][label], outcome["targets"][label]
        previous = earlier["drift_enclosure_per_K_per_15_min"]
        low, high = map(Q, card["drift_enclosure_per_K_per_15_min"])
        need(card["parent_enclosure_per_K_per_15_min"] == previous and low == Q(previous[0]) < high <= Q(previous[1])
             and card["within_desired_width"] is (high - low <= Q(plan["desired_width_per_K_per_15_min"])),
             "inherited global exclusion and nonincreasing upper bound")
        witness = card["upper_witness"]
        profile = list(map(Q, witness["profile_W_m2"]))
        paths = witness["coefficient_paths_per_K"]
        need(len(profile) == len(model["clock_labels"]) and all(abs(x) <= cap for x in profile)
             and set(paths) == set(records), "bounded shared profile on all 48 episodes")
        trials += len(card["trials"])
        if high < Q(previous[1]):
            verify_construction(profile, list(map(Q, earlier["upper_witness"]["profile_W_m2"])), target,
                                witness["construction"], high)
            constructions += 1
        else:
            need(witness == earlier["upper_witness"], "inherited witness retained without improvement")
        attained = Q(0)
        for name, (role, light, warm, cool, power, distance) in records.items():
            path = list(map(Q, paths[name]))
            need(len(path) == len(light) and all(domain[0] <= x <= domain[1] for x in path),
                 "literal coefficient path bounds")
            attained = max(attained, *(abs(a - b) for a, b in pairwise(path)))
            factors = [(1 + g * w, 1 + g * c) for g, w, c in zip(path, warm, cool, strict=True)]
            feasible_assignment((role, light, factors, power, distance, None), profile, target, err, gain, floor)
            witnesses += 1
        need(attained == high, "largest literal step equals the attained endpoint")
        intervals[label] = [low, high]
    return {"status": "PASS", "archived_episodes": len(records), "inherited_strict_exclusions": len(intervals),
            "linked_profile_constructions": constructions, "candidate_rate_trials": trials,
            "literal_episode_witnesses": witnesses, "drift_enclosures": intervals}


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
