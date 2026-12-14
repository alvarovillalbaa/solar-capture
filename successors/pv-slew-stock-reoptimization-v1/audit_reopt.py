"""Rebuild literal schedules, verify dual cuts and close the physical stock ledger."""

from fractions import Fraction as Q
from itertools import accumulate

from audit_lossy_stock import close
from run_stock import cones
from run_reopt import FLOORS, WH, fixed, measured, need


def cuts(path, den, eta, p):
    inc = [g*eta.denominator if g < 0 else min(p*den, g)*eta.numerator for g in path]
    scale = den*eta.denominator*WH
    walk = list(accumulate(inc, initial=0))
    draw = max(accumulate((-v for v in reversed(inc)), lambda x, y: max(0, x+y), initial=0))
    return [Q(v, scale) for v in (-min(walk), max(walk)-walk[-1], draw, walk[-1])], inc, scale


def literal_dual(raw, keys, target, weights, unit, cap, ramp, p, eta, upper):
    y = iter(weights)

    def take():
        value = next(y, None)
        need(type(value) is int and value >= 0, "nonnegative integer dual weight")
        return value

    s0 = -take()
    capacity = -unit-s0
    total = Q(0)
    a, b = eta.numerator, eta.denominator
    for k in keys:
        g = raw[k]
        e, s = [0]*len(g), [0]*len(g)
        for i, available in enumerate(g):
            u, v, w = take(), take(), take()
            total += a*p*u+available*(a*v+w)
            rate = b*(u+v)+w
            s[i] += rate
            s[(i+1) % len(g)] -= rate
            e[i] -= a*v+w
            if i:
                reserve, up, down = take(), take(), take()
                s[i] -= reserve
                capacity += reserve
                e[i] += down-up
                e[i-1] += up-down
                total += ramp*(up+down)
        goal = take()
        total -= goal*target[k]
        total += sum(max(0, x+goal)*min(cap, v+p) for x, v in zip(e, g, strict=True))
        total += upper*WH*sum(max(0, x) for x in s[1:])
        s0 += s[0]
    need(next(y, None) is None, "complete dual multipliers")
    total += upper*WH*(max(0, capacity)+max(0, s0))
    return -total/(WH*unit)


def audit(plan, inputs, base, upper, capture, saved, mark):
    need(all(saved[k] == v for k, v in mark.items()) and Q(saved["frozen_capacity_Wh"]) == upper
         and capture["study"] == plan["study"] and capture["proposal_solver"] == plan["proposal_solver"],
         "same physical boundary, proposal and retained study")
    cap, ramp, power = inputs[6][:3]
    eta = inputs[-1]
    quant = plan["export_integer_scale_per_mW"]
    tolerance = Q(plan["target_shortfall_Wh_per_run"])
    raw = measured(inputs, literal=True)
    need(len(raw) == saved["runs"] == len(base["rows"]) == 100
         and Q(saved["AC_converter_W"]) == Q(power, 1000)
         and Q(saved["tolerance_Wh_per_run"]) == tolerance, "complete registered cohort, tolerance and converter")
    expected, plain = {}, {}
    for row in base["rows"]:
        k = row["date"], row["start_quarter"]
        expected[k] = sum(min(cap, z) for z in raw[k])-Q(row["retained_export_loss_Wh"])*WH
        plain[k] = [Q(row["ratings"]["inherited"][f]) for f in FLOORS]
    floor = {k: v-tolerance*WH for k, v in expected.items()}
    best = None
    lower = Q(0)
    last = []
    start = max(plain, key=lambda k: plain[k][2])
    for idx, (proof, card) in enumerate(zip(capture["proposals"], saved["rounds"], strict=True)):
        keys = [tuple(k) for k in proof["selected"]]
        need(card["selected"] == proof["selected"] and proof["solver_status"] == 0
             and keys == sorted(set(last)|({start} if idx == 0 else set(binders))), "registered candidate progression")
        last = keys
        bound = literal_dual(raw, keys, floor, proof["dual_integers"], plan["dual_integer_scale"],
                             cap, ramp, power, eta, upper)
        need(bound == Q(card["lower_capacity_Wh"]), "independently evaluated residual-corrected lower bound")
        lower = max(lower, bound)
        all_cuts = plain.copy()
        chosen = {}
        shortfall = Q(0)
        for k, path in zip(keys, proof["export_microwatts"], strict=True):
            generation = raw[k]
            envelope = [max(0, min(cap*quant, (p+power)*quant, x)) for p, x in zip(generation, path, strict=True)]
            _, export = cones(envelope, ramp*quant)
            energy = Q(sum(export), quant)
            need(energy >= floor[k] and all(abs(a-b) <= ramp*quant for a, b in zip(export, export[1:])),
                 "independent ramp envelope and retained energy floor")
            shortfall = max(shortfall, (expected[k]-energy)/WH)
            gaps = [p*quant-e for p, e in zip(generation, export, strict=True)]
            m, inc, scale = cuts(gaps, quant, eta, power)
            need(m[-1] >= 0 and min(gaps) >= -power*quant, "exact energy and discharge rating")
            all_cuts[k] = m[:3]
            chosen[k] = (m[:3], inc, scale)
        opening, headroom, depth = (max(column) for column in zip(*all_cuts.values(), strict=True))
        capacity = max(opening+headroom, depth)
        binders = sorted(k for k, (a, b, d) in all_cuts.items()
                         if depth == capacity and d == depth or
                         opening+headroom == capacity and (a == opening or b == headroom))
        need(Q(card["witness_capacity_Wh"]) == capacity and bound <= capacity
             and list(map(Q, card["common_opening_interval_Wh"])) == [opening, capacity-headroom]
             and [tuple(k) for k in card["binding_witness_runs"]] == binders
             and Q(card["maximum_per_run_shortfall_Wh"]) == shortfall, "literal whole-cohort capacity cuts")
        if best is None or capacity < best[0]:
            best = capacity, idx, opening, headroom, chosen
    capacity, winner, opening, headroom, new = best
    need(Q(0) <= lower <= capacity <= upper and winner == saved["selected_round"]
         and list(map(Q, saved["minimum_capacity_Wh"])) == [lower, capacity]
         and list(map(Q, saved["common_opening_interval_Wh"])) == [opening, capacity-headroom],
         "same exact minimum-capacity bracket and opening range")
    steps = runs = 0
    for k, _, den, gaps, loss in fixed.profiles(inputs, independently=True):
        require_loss = sum(min(cap, z) for z in raw[k])-loss*WH
        need(require_loss == expected[k] and min(gaps) >= -power*den, "retained source energy and rating")
        if k in new:
            m, inc, scale = new[k]
        else:
            m, inc, scale = cuts(gaps, den, eta, power)
            need(m[-1] >= 0 and m[:3] == plain[k], "literal retained run cuts")
        close(inc, scale, opening, capacity)
        close(inc, scale, capacity-headroom, capacity)
        runs += 1
        steps += 2*len(inc)
    need(runs == saved["runs"], "every complete run checked at both opening endpoints")
    return {"status": "PASS", "runs_replayed": runs, "closing_stock_steps_checked": steps,
            "dual_certificates_checked": len(saved["rounds"]), "reoptimized_runs": len(new),
            "minimum_capacity_Wh": saved["minimum_capacity_Wh"]}
