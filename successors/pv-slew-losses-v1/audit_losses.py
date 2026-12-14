"""Check the lower cuts, source, and exact finite-stock endpoint witnesses."""

import argparse
from collections import defaultdict
from fractions import Fraction as Q
from itertools import accumulate

from run_losses import ARMS, WH, admitted, bind, encoded, need, outcome, raw_traces, rescale_envelopes, subtotal
from run_stock import cones, literal_days


def reconstruct(a, q, p, cap, power, step, half, shift):
    kernel = 4*half
    den = kernel*shift.denominator
    pref = list(accumulate(a,initial=0))
    n = len(a)
    delta = []
    last = None
    for i,(lo,hi) in enumerate(zip(q,p,strict=True)):
        left,right = i-half,i+half
        points = pref[min(n,right+1)]-pref[max(0,left)]
        if left<0:
            points += pref[-left]
        if right>=n:
            points += pref[n]-pref[2*n-right-1]
        reflected_left = a[left] if left>=0 else a[-left-1]
        reflected_right = a[right] if right<n else a[2*n-right-1]
        signal = (2*points-reflected_left-reflected_right)*shift.denominator+shift.numerator
        level = min((lo+power)*den,cap*den,max(0,(hi-power)*den,signal))
        need(0<=level<=cap*den and abs(level-a[i]*den)<=power*den
             and (last is None or abs(level-last)<=step*den), "inherited feasible local trace")
        delta.append(level-lo*den)
        last = level
    return den,delta


def cuts(a, raw, q, cap, power, step, row):
    deficit = [max(0,x-min(cap,y+power)) for x,y in zip(a,q,strict=True)]
    used = 0
    point,absolute = sum(deficit),sum(deficit)
    for start,width in row["adjacent_windows"]:
        middle,end = start+width,start+2*width
        need(used<=start<middle<end<=len(a) and width*step<cap, "nonoverlapping valid contrast intervals")
        margin = abs(sum(a[start:middle])-sum(a[middle:end]))-step*width**2
        need(margin>0, "positive local ramp discrepancy")
        absolute += margin-sum(deficit[start:end])
        used = end
    headroom = sum(min(power,g-x) for x,g in zip(a,raw,strict=True))
    need([point,absolute,headroom]==[row[k] for k in
         ("pointwise_mW_bins","absolute_mW_bins","above_cap_mW_bins")], "independent universal cut witness")
    return point,absolute,headroom


def backward(q, delta, generation, tick, grid, scale, ratings, eta, reconstruct_path=False):
    _,_,power,cap,initial,_ = ratings
    den = grid*scale
    unit = eta.denominator
    maximum,initial_scaled = cap*den*unit,initial*den*unit
    charge_limit = power*den
    requirement = initial_scaled
    remaining = [initial_scaled]
    for baseline,offset,g in zip(reversed(q),reversed(delta),reversed(generation),strict=True):
        exchange = den*(g-baseline)-offset*tick
        if exchange<0:
            if -exchange>charge_limit:
                return None
            requirement -= exchange*unit
        else:
            requirement = max(0,requirement-min(exchange,charge_limit)*eta.numerator)
        if requirement>maximum:
            return None
        if reconstruct_path:
            remaining.append(requirement)
    if requirement>initial_scaled:
        return None
    if not reconstruct_path:
        return True

    stock = initial_scaled
    total_discharge = total_added = 0
    for baseline,offset,g,after in zip(q,delta,generation,reversed(remaining[:-1]),strict=True):
        export = baseline*den+offset*tick
        margin = g*den-export
        discharge = max(0,-margin)
        discharged = stock-discharge*unit
        added = max(0,after-discharged)
        stock = discharged+added
        need(discharge<=charge_limit and discharged>=0 and stock<=maximum and
             added<=min(charge_limit,max(0,margin))*eta.numerator, "feasible closing stock and converter ledger")
        total_discharge += discharge
        total_added += added
    need(stock==initial_scaled and total_added==total_discharge*unit, "exact terminal reserve with curtailed surplus")
    return Q(total_discharge,den*WH)


def audit(plan, observed, stock, ratings, result, marker):
    need(result["status"]=="PASS" and all(result[k]==v for k,v in marker.items()), "same registered loss result")
    cap,step,power,_,_,half = ratings
    grid = plan["grid"]
    checked = defaultdict(int)
    metered = defaultdict(lambda: defaultdict(Q))
    traces = raw_traces(observed,stock["rows"])
    for (day,start,raw,prior),row in zip(traces,result["rows"],strict=True):
        a = tuple(min(cap,x) for x in raw)
        need((day,start,len(a),sum(a))==(row["date"],row["start_quarter"],row["bins"],row["target_mW_bins"]),
             "literal source timestamps and cap-only run total")
        q,p = rescale_envelopes(a,cap,step,cones)
        scale,delta = reconstruct(a,q,p,cap,power,step,half,Q(prior["guide_shift_scaled"]))
        loss = sum(a)-sum(q)
        need(loss==row["unbuffered_loss_mW_bins"] and sum(delta)==loss*scale,
             "independent unbuffered and full-recovery profile sums")
        point,absolute,headroom = cuts(a,raw,q,cap,power,step,row)
        for arm,g in zip(ARMS,(a,raw),strict=True):
            potential = headroom if arm=="above_cap" else 0
            for key in plan["efficiencies"]:
                item,eta = row["results"][arm][key],Q(key)
                lo,hi = item["coefficient_ticks"]
                need(0<=lo<=hi<=grid and (hi-lo==1 or lo==hi==grid), "exact feasible/infeasible coefficient bracket")
                discharge = backward(q,delta,g,lo,grid,scale,ratings,eta,reconstruct_path=True)
                need(discharge is not None, "independently realized lower coefficient")
                if lo!=hi:
                    need(backward(q,delta,g,hi,grid,scale,ratings,eta) is None,
                         "independent upper coefficient refusal")
                    checked["first_unattainable_ticks"] += 1
                lost = Q(item["witness_loss_Wh"])
                bound = max(Q(0), (1-eta)*point-eta*potential,
                            ((1-eta)*absolute-2*eta*potential)/(1+eta))/WH
                need(lost==Q(loss*(grid-lo),WH*grid) and lost>=bound==Q(item["necessary_loss_Wh"]),
                     "independent lower bound and sealed export loss")
                heat = discharge*(1/eta-1)
                curtailment = Q(sum(g)-sum(a),WH)+lost-heat
                need(curtailment>=0 and heat>=0, "nonnegative exact aggregate losses and spill")
                ledger = metered[f"{arm}|{key}"]
                ledger["delivered_discharge_Wh"] += discharge
                ledger["storage_loss_Wh"] += heat
                ledger["spill_from_admitted_input_Wh"] += curtailment
                checked["closing_paths_checked"] += 1
                checked["closing_bin_positions_checked"] += len(a)
        checked["source_runs_checked"] += 1
        checked["disjoint_contrasts_checked"] += len(row["adjacent_windows"])
    need(encoded(subtotal(result["rows"],plan))==encoded(result["summary"]), "reconciled matched-case totals")
    return {"status":"PASS",**checked,"closing_dispatch_accounting":metered}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    args = cli.parse_args()
    plan,_,source,compact,clipping,stock,ratings,freeze = bind()
    marker = admitted(freeze,args.freeze_sha256)
    study = outcome(marker,args.study_sha256)
    report = audit(plan,literal_days(source,compact,clipping),stock,ratings,study,marker)
    print(encoded(report|{"study_sha256":args.study_sha256}).decode(),end="")


if __name__=="__main__":
    main()
