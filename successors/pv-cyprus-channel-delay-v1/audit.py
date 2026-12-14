"""Reparse the archive and audit grid scores and continuous offset sets."""

from collections import Counter, defaultdict
import csv
from datetime import datetime
from decimal import Decimal
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import json
import sys

from run import HERE, bind, digest, encode, marker, need, read, verify


def archived(bound):
    config,_,_,prior,path = bound[0]
    fields = config["fields"]+["Pdc","Vdc","Idc"]
    observed = []
    dispositions = Counter()
    with path.open(newline="",encoding="utf-8-sig") as stream:
        rows = csv.reader(stream)
        header = next(rows)
        columns = [header.index(field) for field in fields]
        for row in rows:
            label = datetime.strptime(row[0],"%d-%m-%Y %H:%M:%S")
            values = tuple(Q(Decimal(row[k])) if row[k].strip() else None for k in columns)
            problems = []
            for field,v in zip(config["fields"],values[:4],strict=True):
                a,b = config["screens"][field]
                if v is None:
                    problems.append(f"missing/{field}")
                elif not a<=v<=b:
                    problems.append(f"range/{field}")
            dispositions.update(problems or ("eligible",))
            g,_,_,t,p,v,i = values
            observed.append((label,g,t,(p,v*i),not problems))
    need(len(observed)==prior["literal_rows"] and dispositions==prior["row_flags"],"independent source rows")
    return observed


def constraints(values, end, period, widths):
    if end<2 or end+1>=len(values):
        return "missing_shift_neighbor"
    chunk = [values[i] for i in (end-2,end-1,end,end+1)]
    times,light,temp,powers,quality = zip(*chunk)
    if len({x.date() for x in times})!=1:
        return "cross_day_shift"
    if any((t-times[0]).total_seconds()!=j*period for j,t in enumerate(times)):
        return "shift_gap"
    if not all(quality):
        return "ineligible_shift_neighbor"
    if not all(g>widths[1] for g in light):
        return "irradiance_support"
    if not all(p>widths[0] for pair in powers[1:3] for p in pair):
        return "power_support"
    return light,temp[1:3],powers[1:3]


def value_at(irr,s,period):
    index,offset = divmod(s+period,period)
    first = irr[int(index)]
    return first if not offset else ((period-offset)*first+offset*irr[int(index)+1])/period


def energy_ratio(data,s,period,gamma):
    irr,ts,ps = data
    a,b = [value_at(irr,q,period)*(1+gamma*(t-25))
           for q,t in zip((s,s+period),ts,strict=True)]
    return tuple((p1/p0)*(a/b) for p0,p1 in zip(*ps,strict=True))


def grid_scores(values,plan,bound,period):
    weather,dc,*_ = bound[0]
    _,_,widths,gamma,*_ = bound
    monthly = defaultdict(lambda: ([],Counter(),defaultdict(list)))
    for i in range(1,len(values)):
        a,b = values[i-1],values[i]
        if not (a[4] and b[4] and a[1]>=dc["minimum_origin_Gpoa_W_m2"] and
                a[0].date()==b[0].date() and (b[0]-a[0]).total_seconds()==period):
            continue
        keys,refused,series = monthly[b[0].strftime("%Y-%m")]
        data = constraints(values,i,period,widths)
        if isinstance(data,str):
            refused[data]+=1
            continue
        keys.append(i)
        for s in plan["shift_seconds"]:
            for ratio in energy_ratio(data,Q(s),period,gamma):
                discrepancy = abs(ratio-1)/((ratio+1)/2)
                series[str(s)].append(round(discrepancy*plan["relative_error_ticks_per_unit"]))
    result = {}
    for month,(rows,reject,grid) in monthly.items():
        arms = {}
        for s,errors in grid.items():
            ordered = sorted(errors)
            count = len(ordered)
            rank = -(-95*count//100)
            arms[s] = {"sum_ticks":sum(errors),"count":count,"p95_ticks":ordered[rank-1]}
        result[month] = {"scheduled":len(rows)+sum(reject.values()),"matched":len(rows),
                         "matched_ending_rows_sha256":sha256(encode(rows)).hexdigest(),
                         "refusals":reject,"arms":arms}
    return result


def merge(boxes):
    joined = []
    for a,b in sorted(boxes):
        if joined and a<=joined[-1][1]:
            joined[-1]=(joined[-1][0],max(b,joined[-1][1]))
        else:
            joined.append((a,b))
    return joined


def checked_regions(data,widths,coefficients,margin,period):
    light,ts,ps = data
    pp,gg,tt = widths
    powers = [[(b+y)/(a+x) for x,y in product((-pp,pp),repeat=2)]
              for a,b in zip(*ps,strict=True)]
    need(len(powers)==2,"paired electrical readings")
    bounds = [(1-margin)/max(values) for values in powers],[(1+margin)/min(values) for values in powers]
    expected = max(bounds[0]),min(bounds[1])
    shifts = [(-tt,tt),(-tt,tt),coefficients]
    t0,t1 = ts
    heat = sorted((1+g*(t0+x-25))/(1+g*(t1+y-25)) for x,y,g in product(*shifts))
    if expected[0]>expected[1]:
        return []
    lower,upper = expected
    heat_low,heat_high = heat[0],heat[-1]
    def ok(s):
        a,b = value_at(light,s,period),value_at(light,s+period,period)
        return heat_low*(a-gg)/(b+gg)<=upper and heat_high*(a+gg)/(b-gg)>=lower
    probes = {-Q(period),Q(0),Q(period)}
    for index in range(2):
        start = Q((index-1)*period)
        a,b = light[index:index+2]
        da,db = (light[index+1]-a)/period,(light[index+2]-b)/period
        for h,k,e in ((heat_low,upper,-gg),(heat_high,lower,gg)):
            if h*da-k*db:
                offset = (k*(b-e)-h*(a+e))/(h*da-k*db)
                if 0<offset<period:
                    probes.add(start+offset)
    points = sorted(probes)
    return merge([(v,v) for v in points if ok(v)] +
                 [(a,b) for a,b in zip(points,points[1:]) if ok((a+b)/2)])


def diagnostic(values,plan,bound,period,output):
    _, earlier,widths,_,coefficients,margin = bound
    rows_checked = 0
    for key,offsets in (("origins",[0]),("surrounding",plan["around_discovery_ending_label_offsets_s"])):
        candidates = [(record["rows"][1]+off//period,off)
                      for record in earlier["both_channels"] for off in offsets]
        expected = output[key]
        plates = []
        for (end,off),actual in zip(candidates,expected["rows"],strict=True):
            need(actual["source_rows"]==[end-1,end] and actual["relative_to_discovery_s"]==off and
                 actual["ending_label"]==values[end][0].isoformat(),"same frozen neighborhoods")
            support = constraints(values,end,period,widths)
            if isinstance(support,str):
                need(actual["refusal"]==support,"same neighborhood refusal")
            else:
                bounds = checked_regions(support,widths,coefficients,margin,period)
                need([tuple(map(Q,p)) for p in actual["compatible_seconds"]]==bounds,"exact compatibility regions")
                plates.append(bounds)
            rows_checked+=1
        need(expected["scheduled"]==len(candidates) and expected["supported"]==len(plates),"neighborhood denominators")
        probes = sorted({-Q(period),Q(0),Q(period),*(s for boxes in plates for interval in boxes for s in interval)})
        def count(s):
            return sum(any(a<=s<=b for a,b in boxes) for boxes in plates)
        shared = merge([(s,s) for s in probes if count(s)==len(plates)] +
                       [(a,b) for a,b in zip(probes,probes[1:]) if count((a+b)/2)==len(plates)])
        need(shared==[tuple(map(Q,p)) for p in expected["common_seconds"]],"complete common-offset set")
        need(count(Q(expected["one_maximizing_offset_s"]))==max(map(count,probes))==expected["maximum_simultaneous"],
             "sharp simultaneous count")
    return rows_checked


def audit(plan,pin):
    verify(plan,pin)
    source = bind(plan)
    values = archived(source)
    period = source[0][0]["source_seconds"]
    result = HERE/"results/study.json"
    calibration = HERE/"results/calibration.json"
    earlier, later = read(calibration),read(result)
    need(read(HERE/"results/first-attempt.json")==marker(plan,pin) and
         earlier["freeze_sha256"]==later["freeze_sha256"]==pin and later["calibration_sha256"]==digest(calibration),
         "attached first capture and calibration")
    grid = grid_scores(values,plan,source,period)
    selection = grid.pop(plan["calibration_month"])
    winning = min(selection["arms"],key=lambda s:(selection["arms"][s]["sum_ticks"],abs(int(s)),int(s)))
    need(int(winning)==earlier["selected_offset_s"]==later["selected_offset_s"]
         and earlier["scores"]==selection and grid==later["months"],"exact independent month scores and selection")
    better = all(grid[m]["arms"][winning]["sum_ticks"]<grid[m]["arms"]["0"]["sum_ticks"]
                 for m in plan["evaluation_months"])
    need(better==later["strictly_improved_in_every_evaluation_month"],"true evaluation criterion")
    n = diagnostic(values,plan,source,period,later["discovery"])
    point_checks = sum(r["matched"] for r in (selection,*grid.values()))*len(plan["shift_seconds"])*2
    return {"status":"PASS","matched_grid_point_scores":point_checks,"continuous_neighborhood_rows":n,
            "study_sha256":digest(result)}


if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("Usage: python -B audit.py <freeze-sha256>")
    print(json.dumps(audit(read(HERE/"protocol.json"),sys.argv[1])))
