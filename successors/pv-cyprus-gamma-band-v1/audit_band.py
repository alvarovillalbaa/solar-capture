"""Reconstruct the electrical ratios and check the continuous exclusions."""

import argparse
from fractions import Fraction as Q
import sys

from run_band import PROFILE, admit, bind, encode, need, recorded

sys.path.insert(0, str(PROFILE.HERE))
from audit_profile import constraint_bundle, feasible_assignment, match_dual, min_for_episode, observed, via_path_length
sys.path.pop(0)


def raw_transfer(key, rows, power_error, k, domain):
    name, i, j = key
    month, readings, paths = rows[name]
    power = [v for r in readings for v in r[3]]
    _, source_light, t0, _ = readings[i // 2]
    _, destination_light, t1, _ = readings[j // 2]
    start, end = t0 - 25 + k, t1 - 25 - k
    scale = (power[j] - power_error) / (power[i] + power_error) / paths[i][j]
    need(0 <= i < len(power) and 0 <= j < len(power) and t0 - 25 - k > 0
         and end > 0 and 1 + domain[0] * max(start, end) > 0 and domain[1] < 0
         and scale > 0, "positive independent transfer and domains")
    return month, scale, start, end, source_light, destination_light


def at(ab, ba, start, width, correction, residual):
    _, u, t0, t1, x, y = ab
    _, v, t2, t3, z, w = ba
    upper = start + width
    denominator_a, denominator_b = 1 + t1 * upper, 1 + t3 * upper
    a, b = u * (1 + t0 * start) / denominator_a, v * (1 + t2 * start) / denominator_b
    weighted_outbound = b * (a * (x + correction - residual) - (y + residual))
    returning = b * (z - residual) - (w + correction + residual)
    return (weighted_outbound + returning) * denominator_a * denominator_b


def check_certificate(proof, pairs, domain, width, cap, target):
    at_pair = proof["outbound_returning_index"]
    need(type(at_pair) is int and 0 <= at_pair < len(pairs), "registered opposing constraints")
    a, b = pairs[at_pair]
    lo, hi = domain[0], domain[1] - width
    need(lo < hi and list(map(Q, proof["band_start_domain_per_K"])) == [lo, hi]
         and Q(proof["width_per_K"]) == width and Q(proof["target_residual_W_m2"]) == target
         and [Q(d["correction_W_m2"]) for d in proof["cap_endpoints"]] == [-cap, cap],
         "entire band-start and correction domains")
    checked = []
    for edge in proof["cap_endpoints"]:
        c = Q(edge["correction_W_m2"])
        f0, fm, f1 = (at(a, b, x, width, c, target) for x in (lo, (lo + hi) / 2, hi))
        length = hi - lo
        quadratic = 2 * (f0 + f1 - 2 * fm) / length**2
        linear = (f1 - f0) / length - quadratic * length
        global_coefficients = [f0 - linear * lo + quadratic * lo**2, linear - 2 * quadratic * lo, quadratic]
        need(list(map(Q, edge["coefficients_in_ascending_order"])) == global_coefficients,
             "exact denominator-cleared quadratic")
        candidates = {lo: f0, hi: f1}
        if quadratic > 0:
            location = -linear / (2 * quadratic)
            if 0 < location < length:
                candidates[lo + location] = at(a, b, lo + location, width, c, target)
        need(sorted(candidates.items()) == [tuple(map(Q, row)) for row in edge["extremum_candidates"]],
             "all continuous quadratic extrema")
        checked.extend(candidates.items())
    return checked


def check_fit(fit, records, params, model, gamma, cap, threshold):
    scoped = params | {"gamma_arms_per_K": {"band": gamma}}
    groups, err, step, floor = constraint_bundle(scoped, "band", records)
    support = list(range(len(model["clock_labels"])))
    bias = list(map(Q, fit["profile_W_m2"]))
    r = Q(fit["minimum_residual_W_m2"])
    ceiling = Q(model["constructive_residual_ceiling_W_m2"])
    need(fit["support"] == support and fit["cohort"] == "joint" and Q(fit["cap_W_m2"]) == cap
         and len(bias) == len(support) and all(abs(x) <= cap for x in bias)
         and 0 <= r <= min(ceiling, threshold), "feasible profile and target")
    match_dual(fit, groups, floor, ceiling, support, cap, r)
    attained = {"june": [], "august": []}
    registered = {"june": [], "august": []}
    target = Q(model["residual_reference_W_m2"])
    for name, row in groups.items():
        month, light, _, _, _, factors = row
        minimum = min_for_episode(light, bias, factors, floor)
        need(minimum <= r, "all episodes attain the reported optimum")
        feasible_assignment(row, bias, r, err, step, floor)
        attained[month].append(name)
        if minimum <= target:
            registered[month].append(name)
    need(attained == fit["covered_at_minimum"] and registered == fit["covered_at_registered_residual"]
         and len(attained["august"]) == 18 and len(attained["june"]) == 30, "exact retained coverage")
    return len(groups)


def audit(plan, scope, model, source, old, outcome, pin):
    records = observed(model, source)
    need(outcome["study"] == plan["study"] and outcome["freeze_sha256"] == pin
         and outcome["episode_count"] == len(records) == 48, "same measured cohort")
    domain = tuple(map(Q, scope["gamma_range_per_K"]))
    cap = Q(scope["bias_cap_W_m2"])
    params = source[0]
    dp, step, dt = (Q(params[f]) for f in ("power_halfwidth_W", "maximum_scale_step_fraction",
                                          "temperature_halfwidth_K"))
    rows = {}
    for name, role, series in records:
        power = [v for r in series for v in r[3]]
        paths = via_path_length(power, dp, step)
        need(paths is not None, "independent power graph")
        rows[name] = (role, series, paths)
    pairs = []
    for outbound, returning in plan["opposing_pairs"]:
        a, b = [raw_transfer(k, rows, dp, dt, domain) for k in (outbound, returning)]
        need(a[0] == "june" and b[0] == "august"
             and [t // 2 for t in outbound[1:] + returning[1:]] == [3, 1, 1, 3],
             "same opposing time-label roles")
        pairs.append((a, b))
    common = outcome["common_fit"]
    lower, upper = map(Q, old["residual_bracket_W_m2"])
    minimum = Q(common["minimum_residual_W_m2"])
    pinned_fit = next(r["fit"] for r in old["fixed_gamma_fits"] if Q(r["gamma_per_K"]) == domain[0])
    need(Q(common["unique_gamma_per_K"]) == domain[0]
         and lower <= minimum == upper == Q(pinned_fit["minimum_residual_W_m2"]),
         "prior endpoint and common optimum containment")
    values = check_certificate(common["global_proof"], pairs, domain, Q(0), cap, minimum)
    need(min(v for _, v in values) == 0 and all(v > 0 for x, v in values if x > domain[0]),
         "strictly worse everywhere except the common optimum")
    fits = check_fit(pinned_fit, records, params, model, [domain[0]], cap, minimum)
    evaluated = len(values)
    tolerance = Q(plan["band_width_tolerance_per_K"])
    bands = outcome["minimum_bands"]
    need(set(bands) == set(plan["registered_targets_W_m2"]), "all registered residual targets")
    count = 0
    previous = domain[1] - domain[0]
    for target in sorted(bands, key=Q):
        row = bands[target]
        lo, hi = map(Q, row["minimum_width_enclosure_per_K"])
        band = list(map(Q, row["feasible_band_per_K"]))
        need(0 < lo <= hi <= domain[1] - domain[0] and band == [domain[0], domain[0] + hi]
             and lo <= previous, "nested domain and upper band witness")
        previous = hi
        excluded = check_certificate(row["excluded_width_proof"], pairs, domain, lo, cap, Q(target))
        need(all(v > 0 for _, v in excluded), "strict exclusion over all band starts")
        need(row["within_tolerance"] == (hi - lo <= tolerance), "declared numerical width")
        count += row["within_tolerance"]
        evaluated += len(excluded)
        fits += check_fit(row["upper_fit"], records, params, model, band, cap, Q(target))
    return {"status": "PASS", "source_rows": params["source_rows"], "archived_episodes": len(records),
            "certified_common_optima": 1, "verified_width_enclosures": len(bands), "within_tolerance": count,
            "continuous_quadratic_extrema": evaluated, "constructive_episode_checks": fits}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan, scope, model, source, _, old, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    outcome = recorded(marker, args.study_sha256)
    result = audit(plan, scope, model, source, old, outcome, args.freeze_sha256)
    print(encode(result | {"study_sha256": args.study_sha256}).decode(), end="")
