"""Check compulsory intervals and close the feasible retuned export ledger."""

from fractions import Fraction as Q
from math import lcm

from audit_lossy_stock import close
from run_stock import cones
from run_discharge_aux import BINS_PER_HOUR, UW_PER_W, WH, encoded, need, restore


def literal_bounds(raw, cap, ramp, power, floor, eta):
    _, envelope = cones([min(cap, g+power) for g in raw], ramp)
    _, alone = cones([min(cap, g) for g in raw], ramp)
    slack = sum(envelope)-floor
    losses, forced = [], []
    sample_limit = cap//ramp
    for i, g in enumerate(raw):
        if g >= envelope[i]:
            continue
        neighborhood = range(max(0,i-sample_limit), min(len(raw),i+sample_limit+1))
        levels = sorted((envelope[j]-ramp*abs(i-j)-g for j in neighborhood), reverse=True)
        impact = sum(max(v,0) for v in levels)
        if impact <= slack:
            losses.append(impact)
            continue
        cumulative = 0
        for n, value in enumerate(levels, 1):
            cumulative += value
            least = Q(cumulative-slack,n)
            if n==len(levels) or least >= levels[n]:
                break
        need(least > 0 and sum(max(Q(0), v-least) for v in levels) == slack,
             "literal minimum export at a compulsory discharge bin")
        forced.append((impact,least))
    shortage = max(Q(0), floor-sum(alone))
    cuts = sum(v for v,_ in forced)
    ranked = [cuts]
    for contribution in sorted(losses, reverse=True):
        if ranked[-1] >= shortage:
            break
        ranked.append(ranked[-1]+contribution)
    need(ranked[-1] >= shortage, "ample individual falloff caps")
    count = len(forced)+len(ranked)-1
    required = sum((v for _,v in forced), Q(0))
    cycle = eta*(sum(raw)-floor) - (1-eta)*required
    return {"mandatory_discharge_bins": len(forced), "discharge_bins_lower": count,
            "unavoidable_discharge_Wh": required/WH, "no_storage_shortfall_Wh": shortage/WH,
            "retuned_upper_W": cycle*BINS_PER_HOUR/(WH*count) if count else None}


def literal_projection(raw, path, scale, cap, ramp, power, draw_uw, eta):
    a,b = eta.numerator,eta.denominator
    units = lcm(scale*a,1000)
    draw = draw_uw*units//1000
    native = [g*units for g in raw]
    cap_ticks = cap*units
    candidates = []
    for now, stock in zip(native, path, strict=True):
        if stock < 0:
            available_discharge = (-stock)*WH*(units//scale)
            roof = now+max(0, available_discharge-draw)
        else:
            roof = now-stock*WH*b*(units//(scale*a))
        need(roof >= 0, "nonnegative converter export ceiling")
        candidates.append(min(cap_ticks,roof))
    _, out = cones(candidates, ramp*units)
    gains = []
    active = 0
    for g,e in zip(native,out,strict=True):
        delta = g-e
        if delta < 0:
            gains.append(b*(delta-draw))
            active += 1
        else:
            gains.append(a*min(delta,power*units))
    return sum(out), units, out, native, gains, active


def audit(inputs, prior, proposals, existing, saved, marker):
    need(all(saved[k] == v for k,v in marker.items()), "same discharge-auxiliary result marker")
    analysis, paths = restore(inputs, prior, proposals, literal=True)
    capacity = Q(prior["minimum_capacity_Wh"][1])
    opening = list(map(Q,prior["common_opening_interval_Wh"]))
    lo, hi = saved["witness_uW"],saved["next_uW"]
    need(type(lo) is type(hi) is int and 0 <= lo < hi == lo+1, "adjacent witnessed microwatts")
    b = analysis.eta.denominator
    cap,ramp,power = analysis.cap,analysis.ramp,analysis.power
    fixed, retuned, misses = [], [], []
    checked = 0
    for key, card, witness in zip(sorted(analysis.raw),saved["runs"],saved["witness"],strict=True):
        need(card["run"] == witness["run"] == list(key), "complete native run identities")
        path, scale = paths[key]
        raw = analysis.raw[key]
        floor = analysis.energy[key][1]
        active = sum(x < 0 for x in path)
        need(card["fixed_discharge_bins"] == active, "exact archived converter discharge count")
        if active:
            fixed.append((Q(sum(path)*BINS_PER_HOUR,scale*active),key))
        bound = literal_bounds(raw,cap,ramp,power,floor,analysis.eta)
        need(all(encoded(value) == encoded(card[k]) for k,value in bound.items()), "literal cone and cycle bounds")
        if bound["retuned_upper_W"] is not None:
            retuned.append((bound["retuned_upper_W"],key))
        total, units, out, native, gains, active = literal_projection(raw,path,scale,cap,ramp,power,lo,analysis.eta)
        stock_scale = units*b*WH
        margin = (Q(total,units)-floor)/WH
        need(margin >= 0 and margin == Q(witness["margin_Wh"]) and active == witness["discharge_bins"],
             "exact service floor with literal retuned export")
        for i,(before,after,g,e) in enumerate(zip(path,gains,native,out,strict=True)):
            need(0 <= e <= cap*units and e-g <= power*units
                 and (i == 0 or abs(e-out[i-1]) <= ramp*units)
                 and after*scale >= before*stock_scale, "retuned power, slew and dominance of feasible stock")
        for at in opening:
            close(gains, stock_scale, at, capacity)
            checked += len(gains)
        total, units, *_ = literal_projection(raw,path,scale,cap,ramp,power,hi,analysis.eta)
        margin = (Q(total,units)-floor)/WH
        if margin < 0:
            misses.append((margin,key))
    fixed_upper, fixed_key = min(fixed)
    upper, retuned_key = min(retuned)
    missed, miss_key = min(misses)
    need(fixed_upper == Q(saved["fixed_cycle_upper_W"]) and list(fixed_key) == saved["fixed_limiting_run"]
         and upper == Q(saved["retuned_upper_W"]) and list(retuned_key) == saved["retuned_upper_run"]
         and missed == Q(saved["next_margin_Wh"]) and list(miss_key) == saved["next_limiting_run"]
         and Q(existing["fixed_profiles_cycle_upper_W"]) <= fixed_upper <= upper
         and Q(lo,UW_PER_W) <= upper, "exact cohort limits and failed adjacent construction")
    return {"status": "PASS", "runs_checked": len(paths), "stock_steps_closed": checked,
            "adjacent_witness_draws_uW": [lo,hi], "retuned_upper_W": upper}
