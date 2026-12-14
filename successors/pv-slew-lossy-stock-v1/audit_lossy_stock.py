"""Rebuild literal export profiles and independently close the stock ledger."""

from collections import Counter
from fractions import Fraction as Q
from itertools import accumulate
from math import lcm

from run_lossy_stock import WH, need, profiles


def cuts(path,indices):
    pref = list(accumulate(path,initial=0))
    low,high,draw = indices
    a,b = -min(pref),max(pref)-pref[-1]
    drawdown = max(accumulate((-v for v in reversed(path)),lambda x,y:max(0,x+y),initial=0))
    i,j = draw
    need(a==-pref[low] and b==pref[high]-pref[-1]
         and 0<=i<=j<len(pref) and drawdown==pref[i]-pref[j],"literal prefix, suffix and drawdown cuts")
    return a,b,drawdown,pref[-1]


def close(path,scale,opening,capacity):
    grid = lcm(scale,opening.denominator,capacity.denominator)
    factor = grid//scale
    opening_tick = int(opening*grid)
    cap_tick = int(capacity*grid)
    minimum = [opening_tick]
    for increment in reversed(path):
        requirement = max(0,minimum[-1]-increment*factor)
        need(requirement<=cap_tick,"backward reserve fits common capacity")
        minimum.append(requirement)
    need(minimum[-1]<=opening_tick<=cap_tick,"common opening is sufficient")
    stock = opening_tick
    for t,target in zip(path,reversed(minimum[:-1]),strict=True):
        if t<0:
            stock += t*factor
            need(target<=stock<=cap_tick,"mandatory discharge and reserve")
        else:
            added = max(0,target-stock)
            stock += added
            need(added<=t*factor and 0<=stock<=cap_tick,"feasible curtailed charge and stock")
    need(stock==opening_tick,"exact closing terminal stock")


def audit(plan,inputs,result,marker):
    eta = inputs[-1]
    de,ce = Q(plan["discharge_efficiency"]),Q(plan["charge_efficiency"])
    need(all(result[k]==v for k,v in marker.items()) and Q(result["charge_efficiency"])==ce
         and Q(result["discharge_efficiency"])==de and result["native_interval_s"]==10
         and result["scope"]=="frozen_full_preview_export_profiles"
         and result["topology"]==plan["topology"] and result["units"]=={"stock":"Wh","power":"W","native_interval":"s"},
         "same physical boundary and producer")
    ratings = {k:Q(r["AC_charge_W"]) for k,r in result["ratings"].items()}
    need(set(ratings)==set(plan["charge_ratings"])
         and ratings["inherited"]==Q(inputs[6][2],1000)
         and ratings["midpoint"]==(ratings["minimum"]+ratings["inherited"])/2,"registered AC charge ratings")
    best = {k:[Q(0)]*3 for k in ratings}
    peak = minimum = loss_total = Q(0)
    counts = Counter()
    for ((date,start),kind,den,gaps,loss),row in zip(profiles(inputs,independently=True),result["rows"],strict=True):
        raw_charge = Q(row["minimum_AC_charge_W"])*1000*den
        mandatory_discharge = -sum(v for v in gaps if v<0)
        available = sum(min(raw_charge,v) for v in gaps if v>0)
        need(0<=raw_charge<=max(0,max(gaps)) and eta*available==mandatory_discharge,
             "exact first aggregate charge breakpoint")
        d_peak = Q(max(0,-min(gaps)),1000*den)
        need((row["date"],row["start_quarter"],row["profile"],row["bins"])==(date,start,kind,len(gaps))
             and Q(row["mandatory_AC_discharge_W"])==d_peak and Q(row["retained_export_loss_Wh"])==loss,
             "same native run, power and energy")
        peak=max(peak,d_peak)
        minimum=max(minimum,Q(row["minimum_AC_charge_W"]))
        loss_total+=loss
        for key,power in ratings.items():
            trial = row["ratings"][key]
            cap = result["ratings"][key]
            p = power*1000*den
            unit = lcm(p.denominator,eta.denominator*p.denominator)
            limit = int(p*unit)
            path = [unit*v if v<0 else min(unit*v,limit)*eta.numerator//eta.denominator for v in gaps]
            scale = unit*den*WH
            measures = cuts(path,trial["cut_indices"])
            values = [Q(t,scale) for t in measures]
            names = ("opening_floor_Wh","headroom_floor_Wh","range_floor_Wh","unclipped_terminal_gain_Wh")
            need(values==[Q(trial[k]) for k in names] and measures[-1]>=0,"literal capacity and terminal cuts")
            best[key] = [max(a,b) for a,b in zip(best[key],values[:3],strict=True)]
            opening = Q(cap["common_opening_interval_deliverable_Wh"][0])
            close(path,scale,opening,Q(cap["usable_deliverable_Wh"]))
            counts["closing_stock_steps_checked"] += len(path)
        counts["runs_checked"] += 1
        counts[f"{kind}_profiles"] += 1
    for key,(a,b,d) in best.items():
        cap = result["ratings"][key]
        c = max(a+b,d)
        need(Q(cap["usable_deliverable_Wh"])==c and Q(cap["terminal_usable_Wh"])==c/de
             and Q(cap["maximum_interval_drawdown_Wh"])==d
             and list(map(Q,cap["common_opening_interval_deliverable_Wh"]))==[a,c-b],
             "same exact minimum capacity at the common opening stock")
    need(counts["runs_checked"]==plan["run_count"] and Q(result["retained_export_loss_Wh"])==loss_total
         and Q(result["mandatory_AC_discharge_W"])==peak and Q(result["terminal_discharge_W"])==peak/de
         and ratings["minimum"]==minimum,"same aggregate charge, discharge and export boundary")
    return {"status":"PASS","ratings_checked":len(ratings),**counts}
