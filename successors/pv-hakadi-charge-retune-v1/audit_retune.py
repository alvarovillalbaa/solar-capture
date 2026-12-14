"""Prove optimal cyclic export by local supergradients and audit stock."""

from fractions import Fraction as Q
from itertools import accumulate
from math import ceil, lcm

from run_retune import WH, cutoff_check, encoded, need, restore
from audit_lossy_stock import close


def stock(g,e,charge,eta):
    if g >= e:
        return min(g-e,charge)*eta.numerator
    return (g-e)*eta.denominator


def verify_support(raw, row, charge, cap, discharge, ramp, eta, weight):
    exports = row["export_mW"]
    need(len(exports) == len(raw) and weight >= 0, "complete support path")
    a,b = eta.numerator,eta.denominator
    base = weight.denominator*b
    lam = weight.numerator
    # p[i] is a signed normal for the edge e[i+1]-e[i].
    # Keep the whole interval of possible normals; None denotes an unbounded end.
    left = right = 0
    gain = 0
    for i,(g,e) in enumerate(zip(raw,exports,strict=True)):
        highest = min(cap,g+discharge)
        need(type(e) is int and 0 <= e <= highest and (i == 0 or abs(e-exports[i-1]) <= ramp),
             "supported profile meets the ramp and converter bounds")
        lines = (a*charge,a*(g-e),b*(g-e))
        useful = min(lines)
        gain += useful
        slopes = [base-lam*d for d,level in zip((0,a,b),lines,strict=True) if level == useful]
        qlo = min(slopes) if e < highest else None
        qhi = max(slopes) if e > 0 else None
        left = left-qhi if left is not None and qhi is not None else None
        right = right-qlo if right is not None and qlo is not None else None
        step = exports[i+1]-e if i+1 < len(exports) else 0
        if step != -ramp:
            left = max(0,left) if left is not None else 0
        if step != ramp:
            right = min(0,right) if right is not None else 0
        need(left is None or right is None or left <= right, "local supergradient chain admits a signed ramp normal")
    need(row["sum_export_mW_bins"] == sum(exports) and row["stock_gain_ticks"] == gain,
         "literal weighted support objective")
    return sum(exports),gain


def audit_stock(analysis, paths, key, charge, export, card):
    eta = analysis.eta
    den = lcm(*(x.denominator for x in export))
    ce = Q(charge)*eta/WH
    capacity = Q(card["common_capacity_Wh"])
    opening = list(map(Q,card["opening_interval_Wh"]))
    a=b=d=Q(0)
    steps = 0
    for case,(raw,scale) in paths.items():
        if case == key:
            paired = [int(e*den) for e in export]
            raw = [stock(g*den,e,charge*den,eta) for g,e in zip(analysis.raw[key],paired,strict=True)]
            scale = den*eta.denominator*WH
        else:
            unit = lcm(scale,ce.denominator)
            raw = [min(x*(unit//scale),int(ce*unit)) for x in raw]
            scale = unit
        walk = list(accumulate(raw,initial=0))
        need(walk[-1] >= 0, "literal cyclic stock")
        a = max(a,Q(-min(walk),scale))
        b = max(b,Q(max(walk)-walk[-1],scale))
        depth = max(accumulate((-v for v in reversed(raw)),lambda x,y:max(0,x+y),initial=0))
        d = max(d,Q(depth,scale))
        for at in opening:
            close(raw,scale,at,capacity)
            steps += len(raw)
    need(capacity == max(a+b,d) and opening == [a,capacity-b] and steps == 2*card["native_stock_bins"],
         "exact common capacity of the witnessed profiles")
    return steps


def audit(plan, inputs, prior, proposals, before, result, marker):
    need(all(result[k] == v for k,v in marker.items()), "same retuned result marker")
    analysis,paths = restore(inputs,prior,proposals,literal=True)
    key = tuple(plan["reoptimize_run"])
    trace = analysis.raw[key]
    floor = analysis.energy[key][1]
    need(result["reoptimized_case"] == list(key) and result["retained_runs"] == len(paths)-1 == 99,
         "same registered run and complete remainder")
    limits = {r["strings"]:Q(r["AC_upper_W_before_converter"])*1000 for r in before["comparison"]["ten_second_mean"]["prior_counts"]}
    bins = steps = proofs = 0
    for count,row in zip(plan["string_counts"],result["counts"],strict=True):
        ceiling = limits[count]
        need(row["strings"] == count and Q(row["AC_ceiling_mW"]) == ceiling,"archived charge envelope")
        for card,rounding,rating in zip(row["outcomes"],("lower","upper"),(int(ceiling),ceil(ceiling)),strict=True):
            need(card["rounding"] == rounding and card["charge_AC_mW"] == rating and 1 <= card["probes"] <= plan["maximum_dual_probes"],
                 "both milliwatt bounds and the registered search budget")
            weight, fraction = Q(card["dual_weight"]),Q(card["right_mix_fraction"])
            supports = card["supports"]
            profiles = []
            objectives = []
            for entry in supports:
                e,g = verify_support(trace,entry,rating,analysis.cap,analysis.power,analysis.ramp,analysis.eta,weight)
                objectives.append(e+weight*Q(g,analysis.eta.denominator))
                profiles.append(entry["export_mW"])
                bins += len(trace)
                proofs += 1
            if len(profiles) == 1:
                need(fraction == 0,"single attainer")
                export = list(map(Q,profiles[0]))
            else:
                need(len(profiles) == 2 and 0 < fraction < 1 and objectives[0] == objectives[1], "two supports at the same dual price")
                export = [(1-fraction)*e+fraction*f for e,f in zip(*profiles,strict=True)]
            ext = sum(export)
            gain = sum(stock(g,e,rating,analysis.eta) for g,e in zip(trace,export,strict=True))
            margin = (ext-floor)/WH
            need(gain >= 0 and ext == objectives[0] and margin == Q(card["optimal_cycle_margin_Wh"]),
                 "cyclic primal export meets the upper certificate")
            if rounding == "lower" and margin >= 0:
                steps += audit_stock(analysis,paths,key,rating,export,card)
                expected = cutoff_check(inputs,prior,count,Q(card["common_capacity_Wh"]))
                need(encoded(card["cutoff_settings"]) == encoded(expected), "compare each certified stock against the witness")
            else:
                need("common_capacity_Wh" not in card, "sufficient stock only for service-feasible rounded down cases")
    return {"status":"PASS","weighted_certificates":proofs,"literal_support_bins":bins,"stock_steps_closed":steps}
