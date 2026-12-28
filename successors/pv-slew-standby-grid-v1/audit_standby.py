"""Close independent stock ledgers and verify exact limiting cuts."""

from fractions import Fraction as Q
from itertools import accumulate

from audit_lossy_stock import close
from run_stock import cones
from run_standby import WH, capacities, need, restore


def ledgers(paths, draw, bins):
    drain = draw / bins
    prefix_floor = suffix_floor = drawdown = Q(0)
    minimum = None
    for key, (path, scale) in paths.items():
        unit = scale*drain.denominator
        shifted = [entry*drain.denominator-scale*drain.numerator for entry in path]
        prefix = list(accumulate(shifted, initial=0))
        prefix_floor = max(prefix_floor, Q(-min(prefix), unit))
        suffix_floor = max(suffix_floor, Q(max(prefix)-prefix[-1], unit))
        deepest = max(accumulate((-v for v in reversed(shifted)), lambda a,b: max(0,a+b), initial=0))
        drawdown = max(drawdown, Q(deepest, unit))
        total = Q(prefix[-1], unit)
        if minimum is None or total < minimum[0]:
            minimum = total, key
        yield shifted, unit, (prefix_floor, suffix_floor, drawdown, minimum)


def witness_cut(card, paths, draw, bins, capacity):
    kind, spans = card["kind"], card["intervals"]
    need(len(spans) == (2 if kind == "shared_opening" else 1), "tight cut has all participating segments")
    total, length = Q(0), 0
    for part in spans:
        path, scale = paths[tuple(part["run"])]
        a, b = part["start"], part["stop"]
        need(0 <= a <= b <= len(path), "tight cut addresses a registered run and bins")
        total += Q(sum(path[a:b]), scale) - draw*(b-a)/bins
        length += b-a
    need(length > 0, "the cut excludes every higher standby draw")
    if kind == "cycle":
        path, _ = paths[tuple(spans[0]["run"])]
        need((spans[0]["start"], spans[0]["stop"]) == (0, len(path)) and total == 0, "whole-run cycle binds")
    elif kind == "shared_opening":
        path, _ = paths[tuple(spans[1]["run"])]
        need(spans[0]["start"] == 0 and spans[1]["stop"] == len(path) and total == -capacity,
             "prefix and suffix cannot exceed common headroom")
    else:
        need(kind == "interval" and total == -capacity, "one internal drawdown binds")


def audit_relaxation(analysis, bins, expected):
    # For any export above the floor, sum(stock gain + price*export) at
    # independent interval maxima and subtract price times the floor.
    a, b = analysis.eta.numerator, analysis.eta.denominator
    values = []
    checked = 0
    for key, trace in analysis.raw.items():
        _, roof = cones([min(g+analysis.power, analysis.cap) for g in trace], analysis.ramp)
        sums = [0, 0, 0]
        for g, u in zip(trace, roof, strict=True):
            knots = (0, max(0, min(u, g-analysis.power)), min(u, g), u)
            native = [(e, min(a*analysis.power, a*(g-e), b*(g-e))) for e in knots]
            for j, price in enumerate((0, a, b)):
                sums[j] += max(net + price*e for e, net in native)
        limit = min(net-price*analysis.energy[key][1] for net, price in zip(sums, (0,a,b), strict=True))
        values.append((limit*bins/(WH*b*len(trace)), key))
        checked += len(trace)
    upper, key = min(values)
    need(upper == Q(expected["standby_upper_W"]) and list(key) == expected["limiting_run"],
         "separable support inequality proves the retuned cycle limit")
    return checked


def audit(plan, inputs, prior, proposals, result, marker):
    need(all(result[k] == v for k, v in marker.items()), "same standby result marker")
    analysis, paths = restore(inputs, prior, proposals, literal=True)
    bins = Q(3600, plan["interval_s"])
    terminal_limit = min(Q(sum(path)*bins, scale*len(path)) for path, scale in paths.values())
    need(result["runs"] == len(paths) == 100 and Q(result["fixed_profiles_cycle_upper_W"]) == terminal_limit,
         "complete measured-run roster and exact unconstrained cycle limit")
    checked = 0
    for card, (capacity, settings) in zip(result["capacity_limits"], capacities(prior), strict=True):
        need(Q(card["capacity_Wh"]) == capacity and card["settings"] == settings, "same capacity and cell setting pins")
        draw = Q(card["maximum_standby_W"])
        opening = list(map(Q, card["common_opening_interval_Wh"]))
        need(0 <= draw <= terminal_limit and 0 <= opening[0] <= opening[1] <= capacity, "admissible standby and stock")
        for shifted, unit, state in ledgers(paths, draw, bins):
            for at in opening:
                close(shifted, unit, at, capacity)
            checked += len(shifted)*len(opening)
        a, b, depth, (gain, _) = state
        need([a, capacity-b] == opening and depth <= capacity and gain >= 0, "exact common opening interval")
        witness_cut(card["limiting_cut"], paths, draw, bins, capacity)
    for draw, card in zip(map(Q, plan["draw_W"]), result["sweep"], strict=True):
        for _, _, state in ledgers(paths, draw, bins):
            pass
        a, b, depth, (gain, key) = state
        need(draw == Q(card["draw_W"]) and gain == Q(card["minimum_unclipped_gain_Wh"])
             and list(key) == card["minimum_gain_run"], "exact fixed-profile cycle at each registered load")
        if gain < 0:
            need(card["capacity_Wh"] is card["common_opening_interval_Wh"] is None, "total loss excludes cyclic operation")
        else:
            c = max(a+b, depth)
            need(Q(card["capacity_Wh"]) == c and list(map(Q, card["common_opening_interval_Wh"])) == [a,c-b],
                 "exact prefix and suffix capacity cuts")
    priced = audit_relaxation(analysis, bins, result["retuned_cycle_relaxation"])
    return {"status": "PASS", "fixed_runs_checked": len(paths), "stock_steps_closed": checked,
            "capacity_thresholds_checked": len(result["capacity_limits"]), "relaxation_bins_checked": priced}
