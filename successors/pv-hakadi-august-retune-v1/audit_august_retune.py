"""Verify August redistribution with literal source and stock balances."""

from fractions import Fraction as Q
from itertools import accumulate
from math import lcm

from audit_charge_threshold import verify_optimum
from audit_lossy_stock import close
from audit_slew import cones
from run_august_retune import WH, encoded, need, problem
from run_lossy_stock import increments


def cuts(path, scale):
    p = list(accumulate(path, initial=0))
    draw = max(h - v for h, v in zip(accumulate(p, max), p, strict=True))
    return tuple(Q(v, scale) for v in (-min(p), max(p) - p[-1], draw, p[-1]))


def common(records):
    opening = max(row[0] for row in records)
    headroom = max(row[1] for row in records)
    depth = max(row[2] for row in records)
    capacity = max(depth, opening + headroom)
    return capacity, [opening, capacity - headroom]


def literal_reference(generation, path, scale, a):
    exact = [Q(step, scale) * WH for step in path]
    limits = []
    for g, delivered in zip(generation, exact, strict=True):
        gap = delivered / a.eta if delivered > 0 else delivered
        limits.append(min(a.cap, g + a.power, g - gap))
    den = lcm(*(x.denominator for x in limits))
    return cones([int(x * den) for x in limits], a.ramp * den)[1], den


def witness_path(a, ref, den, key, start, stop, extra, drop, step, mix):
    raw = a.raw[key]
    floor = a.energy[key][1]

    def at(offset):
        limits = []
        for i, (g, e) in enumerate(zip(raw, ref, strict=True)):
            if start <= i < stop:
                upper = max(0, e - offset * den)
            elif e < g * den:
                upper = min(g * den, a.cap * den, e + extra * 1000 * den)
            else:
                upper = e
            limits.append(upper)
        return cones(limits, a.ramp * den)[1]

    lo = at(drop)
    need(drop % step == 0 and 0 <= drop <= a.cap and sum(lo) >= floor * den, "feasible donor grid endpoint")
    if drop + step > a.cap:
        need(mix == 0, "last allowable donor increment")
        return lo, den
    hi = at(drop + step)
    x, y = sum(lo), sum(hi)
    need(y < floor * den and 0 <= mix < 1 and (1 - mix) * x + mix * y == floor * den,
         "adjacent infeasible donor and exact export interpolation")
    m, n = mix.numerator, mix.denominator
    return [(n - m) * u + m * v for u, v in zip(lo, hi, strict=True)], den * n


def track(a, key, wave, den, rate):
    g = a.raw[key]
    need(len(g) == len(wave) and all(0 <= e <= min(a.cap, gen + a.power) * den for gen, e in zip(g, wave, strict=True))
         and all(abs(x - y) <= a.ramp * den for x, y in zip(wave, wave[1:]))
         and sum(wave) >= a.energy[key][1] * den, "literal pointwise export, slew and service")
    return increments([gen * den - e for gen, e in zip(g, wave, strict=True)], den, a.eta, rate / 1000)


def audit(plan, inputs, threshold, fixed, result, marker):
    inherited, a, paths, june, august, start, stop, rating, _ = problem(inputs, threshold, fixed, literal=True)
    need(all(result[k] == v for k, v in marker.items()) and Q(result["charge_AC_mW"]) == rating
         and result["strings"] == threshold["strings"] and result["June"] == list(june)
         and result["August"] == list(august) and result["donor_interval"] == [start, stop]
         and Q(result["capacity_target_Wh"]) == Q(fixed["capacity_target_Wh"]), "same pinned retune and service")
    margin, june_export, support_bins = verify_optimum(a, june, threshold["witness"], inherited["maximum_dual_probes"])
    june_den = lcm(*(e.denominator for e in june_export))
    june_track = track(a, june, [int(e * june_den) for e in june_export], june_den, rating)
    need(margin == 0, "June 22 retains its exact floor and charge lower bound")

    retained = {}
    for case, (inc, scale) in paths.items():
        if case == june:
            continue
        ceiling = rating * a.eta / WH
        unit = lcm(scale, ceiling.denominator)
        limit = int(ceiling * unit)
        retained[case] = [min(limit, x * (unit // scale)) for x in inc], unit
    archived = retained.pop(august)
    archived_cuts = cuts(*archived)
    need(len(retained) == result["retained_runs"] == 98, "complete retained schedule roster")
    before = [cuts(*values) for values in retained.values()]
    lower, _ = common(before)
    before.append(cuts(*june_track))
    original, _ = common(before + [archived_cuts])
    need(Q(result["unchanged_capacity_lower_Wh"]) == lower and Q(result["full_prior_capacity_Wh"]) == original
         and Q(-sum(archived[0][start:stop]), archived[1]) == archived_cuts[2]
         == Q(threshold["common_capacity_Wh"]) and all(row[3] >= 0 for row in before), "literal binding cut and unchanged lower bound")

    ref, den = literal_reference(a.raw[august], *archived, a)
    equivalent, eq_scale = track(a, august, ref, den, rating)
    need(all(x * archived[1] == y * eq_scale for x, y in zip(equivalent, archived[0], strict=True)), "same stock on the reference profile")
    best = None
    best_path = None
    for extra, card in zip(plan["receiver_increases_W"], result["candidates"], strict=True):
        drop = card["last_donor_decrement_mW"]
        mix = Q(card["next_donor_mix"])
        wave, scale = witness_path(a, ref, den, august, start, stop, extra, drop, plan["donor_search_step_mW"], mix)
        new_track = track(a, august, wave, scale, rating)
        aug = cuts(*new_track)
        capacity, opening = common(before + [aug])
        service = (Q(sum(wave), scale) - a.energy[august][1]) / WH
        move = (Q(sum(ref[start:stop]), den) - Q(sum(wave[start:stop]), scale)) / WH
        need(extra == card["receiver_increase_W"] and Q(card["common_capacity_Wh"]) == capacity
             and list(map(Q, card["opening_interval_Wh"])) == opening and Q(card["August_drawdown_Wh"]) == aug[2]
             and Q(card["August_cycle_gain_Wh"]) == aug[3] and Q(card["service_surplus_Wh"]) == service
             and Q(card["donor_export_reduction_Wh"]) == move, "independent exact result for the registered candidate")
        if aug[3] >= 0 and (best is None or capacity < Q(best["common_capacity_Wh"])):
            best, best_path = card | {"export_coordinate_scale": scale, "export_ticks": wave}, new_track
    need(encoded(best) == encoded(result["witness"]), "best cyclic witness in the registered family")
    steps = 0
    if best is not None:
        capacity = Q(best["common_capacity_Wh"])
        for increments_, scale in [*retained.values(), june_track, best_path]:
            for opening in best["opening_interval_Wh"]:
                close(increments_, scale, Q(opening), capacity)
                steps += len(increments_)
    need(result["attains_target"] == (best is not None and Q(best["common_capacity_Wh"]) <= Q(fixed["capacity_target_Wh"]))
         and result["attains_fixed_roster_stock_lower"] == (best is not None and Q(best["common_capacity_Wh"]) == lower),
         "attainment compares verified stock with the correct bounds")
    return {"status": "PASS", "weighted_June_support_bins": support_bins, "August_candidates_checked": len(result["candidates"]),
            "stock_steps_closed": steps, "attains_target": result["attains_target"],
            "attains_fixed_roster_stock_lower": result["attains_fixed_roster_stock_lower"]}
