"""Verify binary count elimination, stock and inherited cutoff resources."""

from fractions import Fraction as Q
from math import ceil

from run_count import WH, encoded, need, parameters, resource, restore
from audit_retune import audit_stock, stock, verify_support


def certificate(plan, analysis, key, card, rounding, rate):
    raw = analysis.raw[key]
    need(card["rounding"] == rounding and card["charge_AC_mW"] == rate
         and 0 < card["probes"] <= plan["maximum_dual_probes"],"registered rated support search")
    price,w = Q(card["dual_weight"]),Q(card["right_mix_fraction"])
    supports = card["supports"]
    scores = []
    for row in supports:
        value, gain = verify_support(raw,row,rate,analysis.cap,analysis.power,analysis.ramp,analysis.eta,price)
        scores.append(value+price*Q(gain,analysis.eta.denominator))
    if len(supports) == 1:
        need(w == 0,"single attainer")
        export = list(map(Q,supports[0]["export_mW"]))
    else:
        need(len(supports) == 2 and 0 < w < 1 and scores[0] == scores[1],"paired attainers at one dual price")
        export = [(1-w)*a+w*b for a,b in zip(supports[0]["export_mW"],supports[1]["export_mW"],strict=True)]
    margin = (sum(export)-analysis.energy[key][1])/WH
    gain = sum(stock(g,e,rate,analysis.eta) for g,e in zip(raw,export,strict=True))
    need(gain >= 0 and sum(export) == scores[0] and margin == Q(card["optimal_cycle_margin_Wh"]),
         "cyclic primal equals the certified upper support")
    return margin,export,len(raw)*len(supports)


def audit(plan, inputs, prior, proposals, charge, before, result, marker):
    need(all(result[k] == v for k,v in marker.items()), "same integer count replay marker")
    analysis,paths = restore(inputs,prior,proposals,literal=True)
    key = tuple(before["reoptimized_case"])
    need(result["reoptimized_case"] == list(key) and result["retained_runs"] == len(paths)-1 == 99,
         "same registered problem run and remaining profiles")
    unit,lo,hi = parameters(plan,charge,before,analysis.power)
    bins = 0
    for trial in result["trials"]:
        n = trial["strings"]
        need(hi-lo > 1 and n == (lo+hi)//2, "integer count bracket search")
        margin,_,checked = certificate(plan,analysis,key,trial,"upper",ceil(min(unit*n,analysis.power)))
        bins += checked
        if margin < 0:
            lo = n
        else:
            hi = n
    need(hi-lo == 1 and lo == result["last_excluded_count"] and hi == result["first_count_not_excluded"],
         "exact adjacent count bracket")
    card = result["conservative_witness"]
    rate = int(min(unit*hi,analysis.power))
    need(card["strings"] == hi, "same first candidate count")
    margin,export,checked = certificate(plan,analysis,key,card,"lower",rate)
    bins += checked
    steps = 0
    if margin >= 0:
        steps = audit_stock(analysis,paths,key,rate,export,card)
        need(encoded(resource(plan,inputs,hi,Q(card["common_capacity_Wh"]))) == encoded(card["scaled_cutoff_settings"]),
             "compare literal witnessed capacity against scaled fixed-program stock")
    else:
        need("common_capacity_Wh" not in card, "no finite-stock witness without cyclic service")
    return {"status":"PASS","weighted_support_bins":bins,"stock_steps_closed":steps,
            "last_excluded_count":lo,"first_count_not_excluded":hi}
