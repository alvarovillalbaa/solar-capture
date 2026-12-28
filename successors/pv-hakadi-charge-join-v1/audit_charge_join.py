"""Verify cycle limits with literal kernels and a supporting export price."""

from fractions import Fraction as Q

from run_stock import cones
from run_charge_join import need, restore


def audit(plan, inputs, prior, proposals, cells, result, marker):
    need(all(result[k] == v for k,v in marker.items()), "same charge join")
    analysis,paths = restore(inputs,prior,proposals,literal=True)
    eta = Q(plan["charge_efficiency"])
    loss = eta**2
    nameplate = Q(analysis.power,1000)
    need(loss == analysis.eta and nameplate == Q(result["discharge_rating_AC_W"])
         and result["charge_and_discharge_efficiency"] == plan["charge_efficiency"], "unchanged power and conversion assumptions")
    steps = 0
    fixed_limits,retuned_limits = [],[]
    for key, card in zip(sorted(analysis.raw),result["runs"],strict=True):
        need(list(key) == card["run"], "complete run identity")
        fixed,relaxed = (Q(card[k]) for k in ("fixed_AC_minimum_W","retuned_AC_necessary_W"))
        need(0 <= relaxed <= fixed <= nameplate, "nested literal charge limits")
        path,scale = paths[key]
        threshold = fixed*scale*loss/360
        debit = -sum(min(0,x) for x in path)
        need(sum(min(x,threshold) for x in path if x>0) == debit
             and ((not debit and not fixed) or 0 < threshold <= max(path)),
             "exact finite-stock-independent fixed cycle, positive left slope when required")
        floor = analysis.energy[key][1]
        raw = analysis.raw[key]
        _,envelope = cones([min(analysis.cap,g+analysis.power) for g in raw],analysis.ramp)
        pv = sum(min(e,g) for e,g in zip(envelope,raw,strict=True))
        if floor <= pv:
            need(relaxed == 0, "pointwise PV capacity meets the relaxed export floor")
        else:
            limit = relaxed*1000
            support = Q(0)
            influence = 0
            for g,u in zip(raw,envelope,strict=True):
                # Unit price of AC export bounds net stock plus export on
                # each bin. Probe the actual gain's breakpoints.
                points = (Q(0),min(g,u),max(0,min(u,g-limit)),u)
                support += max(e+min(loss*limit,loss*(g-e),g-e) for e in points)
                influence = max(influence,g-u)
            need(support == floor and 0 < limit <= influence,
                 "supporting price excludes every smaller charge limit")
        fixed_limits.append(fixed)
        retuned_limits.append(relaxed)
        steps += len(raw)
    fixed,relaxed = max(fixed_limits),max(retuned_limits)
    need(fixed == Q(result["maximum_fixed_need_W"]) and relaxed == Q(result["maximum_retuned_lower_W"])
         and len(fixed_limits) == 100, "registered global charge bounds")
    targets = (("fixed_exports",fixed),("retuned_relaxation",relaxed),("full_converter_rating",nameplate))
    for title,key in (("instantaneous","instantaneous_terminal_upper_W"),("ten_second_mean","ten_second_terminal_upper_W")):
        limit = Q(cells["asynchronous_series_pair_upper"][key])
        card = result["comparison"][title]
        need(Q(card["series_pair_terminal_upper_W"]) == limit, "pinned cell upper bound")
        for label,target in targets:
            n = card["minimum_strings"][label]
            need((n-1)*limit < target*eta <= n*limit, "smallest integer count passing the upper-bound comparison")
        for n,row in zip(plan["previous_string_counts"],card["prior_counts"],strict=True):
            need(n == row["strings"] and eta*Q(row["AC_upper_W_before_converter"]) == n*limit
                 and [label for label,value in targets if n*limit < eta*value] == row["excluded_services"],
                 "exact necessary comparison for every previous count")
    return {"status":"PASS","runs_checked":len(fixed_limits),"stock_and_ramp_bins_checked":steps,"producer_json_only":True}
