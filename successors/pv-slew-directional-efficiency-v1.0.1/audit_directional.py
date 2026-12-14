"""Verify exact directional duals, export and cyclic stock witnesses."""

from collections import Counter
from fractions import Fraction as Q
from itertools import accumulate, pairwise

from run_stock import literal_days
from run_directional import WH, encoded, need, runs, summarize


def verify_dual(raw, cap, step, target, arm, proposal, quantum):
    count = len(raw)
    weights = iter(proposal["dual_weights"])
    equality = proposal["equality_weight"]
    need(type(equality) is int, "signed exact equality weight")
    deficits = [next(weights) for _ in raw]
    need(all(type(v) is int and v >= 0 for v in deficits), "valid deficit weights")
    linear = [v+equality for v in deficits]
    constant = -(equality*target + sum(w*g for w, g in zip(deficits, raw, strict=True)))
    directions = {"symmetric": (1, -1), "up_only": (1,), "down_only": (-1,)}[arm]
    for i in range(1, count):
        for sign in directions:
            w = next(weights)
            need(type(w) is int and w >= 0, "valid retained ramp weights")
            linear[i] += sign*w
            linear[i-1] -= sign*w
            constant -= w*step
    need(next(weights, None) is None, "exact row inventory")
    # Evaluate the signed relaxation at the separately minimizing box corners.
    e, d = [cap if v < 0 else 0 for v in linear], [cap if v > quantum else 0 for v in deficits]
    value = constant+sum(x*c+y*(quantum-w) for x, c, y, w in zip(e, linear, d, deficits, strict=True))
    return max(Q(value, quantum), Q(0))


def verify_export(raw, cap, step, target, arm, p, quantum):
    proposed = [min(cap*quantum, max(0, e)) for e in p]
    need(len(proposed) == len(raw) and all(type(e) is int for e in p), "integral proposed export for each measured bin")
    delta = step*quantum
    forward = [q+i*delta for i, q in enumerate(accumulate((u-i*delta for i, u in enumerate(proposed)), min))]
    rear = [q+i*delta for i, q in enumerate(accumulate((u-i*delta for i, u in enumerate(reversed(proposed))), min))][::-1]
    if arm == "symmetric":
        bounds = [min(a, b) for a, b in zip(forward, rear, strict=True)]
    else:
        bounds = forward if arm == "up_only" else rear
    before = [Q(v, quantum) for v in bounds]
    total = sum(before)
    if total < target:
        remain = Q((len(raw)*cap)-target, (len(raw)*cap)-total)
        return [cap+(q-cap)*remain for q in before]
    if total > target:
        return [q*target/total for q in before]
    return before


def verify_cycle(path, raw, cap, step, target, arm):
    need(all(0 <= e <= cap for e in path) and sum(path) == target, "exact clipped total and export bounds")
    for a, b in pairwise(path):
        need((arm == "up_only" or a-b <= step) and (arm == "down_only" or b-a <= step), "retained directed ramp")
    discount = [max(Q(0), e-g) for e, g in zip(path, raw, strict=True)]
    charging = [max(Q(0), g-e) for e, g in zip(path, raw, strict=True)]
    available = sum(charging)
    need(available-sum(discount) == sum(raw)-target >= 0, "native above-cap energy balance")
    eta = sum(discount)/available if available else Q(0)
    opening = sum(raw)
    stored = Q(opening)
    converter = max(cap, max(raw))
    for g, e, c, d in zip(raw, path, charging, discount, strict=True):
        stored += eta*c-d
        need(0 <= stored <= 2*opening and max(c, d) <= converter and g+d == e+c,
             "each bin respects exact cyclic ledger and redundant hardware")
    need(stored == opening, "closing stock equals opening")
    return sum(discount), eta


def audit(plan, solver, context, captured, saved, marker):
    _, source, compact, clipping, *_ = context
    need(all(saved[k] == v for k, v in marker.items())
         and all(solver["proposal_solver"][k] == v for k, v in captured["solver_versions"].items())
         and set(captured["solver_versions"]) == {"scipy", "numpy"}, "same retained proposal environment and identity")
    counts = Counter()
    for fields, trial, row in zip(runs(plan, context, literal_days(source, compact, clipping)),
                                  captured["cases"], saved["rows"], strict=True):
        key, raw, cap, step, target = fields
        need(row["case"] == key == trial["case"] and row["bins"] == len(raw) and row["proposal_status"] == trial["status"],
             "same independent source role")
        if trial["status"] == "PROPOSED":
            lower = verify_dual(raw, cap, step, target, key[2], trial, solver["dual_denominator"])
            path = verify_export(raw, cap, step, target, key[2], trial["export_microwatts"], solver["microwatts_per_milliwatt"])
            counts["dual_discharge_certificates"] += 1
        else:
            need(trial["status"] == "FAILED", "retained failed proposal")
            lower, path = Q(0), [Q(target, len(raw))]*len(raw)
            counts["fallback_profiles"] += 1
        surplus = sum(raw)-target
        if not surplus:
            direction = {"symmetric": (1, -1), "up_only": (1,), "down_only": (-1,)}[key[2]]
            direct = max(0, max(s*(b-a)-step for a, b in pairwise(raw) for s in direction))
            lower = max(lower, Q(direct, 2))
            if not direct:
                path = list(raw)
            counts["zero_surplus_roles"] += 1
        upper, eta = verify_cycle(path, raw, cap, step, target, key[2])
        minimum = lower/(surplus+lower) if surplus+lower else Q(0)
        need(0 <= lower <= upper and list(map(Q, row["minimum_discharge_Wh"])) == [lower/WH, upper/WH]
             and list(map(Q, row["minimum_efficiency"])) == [minimum, eta]
             and row["width_target_met"] == (eta-minimum <= Q(plan["efficiency_width_target"]))
             and Q(row["excess_input_Wh"]) == Q(surplus, WH), "same audited threshold interval")
        counts["matched_runs_and_arms"] += 1
        counts["exact_native_stock_steps"] += len(raw)
    need(counts["matched_runs_and_arms"] == len(plan["focus_runs"])*len(plan["arms"])
         and encoded(saved["summary"]) == encoded(summarize(plan, saved["rows"])), "complete paired threshold summary")
    return {"status": "PASS", **counts}
