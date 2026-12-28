"""Verify the charger threshold from weighted optima and literal stock."""

from fractions import Fraction as Q

from audit_count import certificate
from audit_retune import audit_stock, stock, verify_support
from run_charge_threshold import WH, bounds, encoded, need, resource, restore


def verify_optimum(analysis, key, card, max_probes):
    rating = Q(card["charge_AC_mW"])
    scale = rating.denominator
    eta = analysis.eta
    price = Q(card["dual_weight"])
    trace = [g * scale for g in analysis.raw[key]]
    need(scale == card["power_coordinate_scale"] and 0 < card["probes"] <= max_probes, "exact coordinate and probe scale")
    objectives = []
    for row in card["supports"]:
        exported, gain = verify_support(trace, row, rating.numerator, analysis.cap * scale, analysis.power * scale,
                                        analysis.ramp * scale, eta, price)
        objectives.append(exported + price * Q(gain, eta.denominator))
    fraction = Q(card["right_mix_fraction"])
    profiles = [support["export_mW"] for support in card["supports"]]
    if len(profiles) == 1:
        need(fraction == 0, "single cyclic support has no blend")
        export = [Q(v, scale) for v in profiles[0]]
    else:
        need(len(profiles) == 2 and objectives[0] == objectives[1] and 0 < fraction < 1,
             "two attaining profiles at one dual price")
        export = [((1 - fraction) * a + fraction * b) / scale for a, b in zip(*profiles, strict=True)]
    objective = sum(export)
    margin = (objective - analysis.energy[key][1]) / WH
    gain = sum(stock(g, e, rating, eta) for g, e in zip(analysis.raw[key], export, strict=True))
    need(gain >= 0 and scale * objective == objectives[0] and margin == Q(card["optimal_cycle_margin_Wh"]),
         "literal feasible cycle attains the exact dual bound")
    return margin, export, len(trace) * len(profiles)


def audit(plan, count_plan, inputs, prior, proposals, charge, before, saved, marker):
    need(all(saved[k] == v for k, v in marker.items()), "same charge threshold capture")
    analysis, paths = restore(inputs, prior, proposals, literal=True)
    key, low, high, retained = bounds(before, charge, analysis)
    count = before["first_count_not_excluded"]
    need(saved["reoptimized_case"] == list(key) and saved["retained_runs"] == len(paths) - 1 == 99
         and saved["strings"] == count, "inherited count, critical run and retained roster")
    cards = [saved["strict_exclusion"], saved["witness"]]
    lower, upper = [Q(c["charge_AC_mW"]) for c in cards]
    (negative, _, lower_bins), (surplus, export, upper_bins) = [
        verify_optimum(analysis, key, c, plan["maximum_dual_probes"]) for c in cards
    ]
    need(retained < low <= lower < upper <= high and negative < 0 <= surplus, "adjacent exclusion and witness")
    strict, _, strict_bins = certificate(count_plan, analysis, key, before["conservative_witness"], "lower", high)
    exact = surplus == 0 and strict > 0 and upper < high
    need(saved["candidate_is_exact"] == exact and (exact or upper - lower <= Q(1, plan["milliwatt_subdivisions"])),
         "a higher strict attainer and concavity give exact exclusion, or a microwatt bracket")
    stock_steps = audit_stock(analysis, paths, key, upper, export, saved)
    work = Q(saved["common_capacity_Wh"])
    measured = Q(charge["comparison"]["ten_second_mean"]["series_pair_terminal_upper_W"])
    needed = upper * Q(charge["charge_and_discharge_efficiency"]) / (1000 * count)
    need(0 < needed <= measured and Q(saved["per_string_required_terminal_W"]) == needed
         and Q(saved["per_string_measured_terminal_ceiling_W"]) == measured
         and Q(saved["fractional_terminal_power_reduction"]) == (measured - needed) / measured
         and Q(saved["retained_profiles_maximum_charge_AC_W"]) == retained / 1000
         and Q(saved["charge_converter_headroom_W"]) == (high - upper) / 1000
         and Q(saved["prior_capacity_margin_Wh"]) == Q(before["conservative_witness"]["common_capacity_Wh"]) - work
         and encoded(saved["scaled_cutoff_settings"]) == encoded(resource(count_plan, inputs, count, work)),
         "common stock and terminal ceilings bind to the same hardware comparison")
    return {"status": "PASS", "exact_charge_threshold": exact,
            "weighted_support_bins": lower_bins + upper_bins + strict_bins, "stock_steps_closed": stock_steps}
