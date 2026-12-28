"""Rebuild matched span geometry, gains, daily energy and exact leaders."""

from collections import Counter, defaultdict
import csv
from fractions import Fraction as Q
import json

from independent_tri import matrix,samples,verify_gain
from run_energy import BOOK,FULL,OWNER,encoded,require


def timestamps(path,month):
    with path.open(newline="",encoding="ascii") as file:
        rows = csv.DictReader(file,delimiter=";",skipinitialspace=True)
        for i,row in enumerate(rows,2):
            date,time = row["Date"],row["Time"]
            day,mon,year = date.split(".")
            label = f"{year}-{mon}-{day}"
            h,m,s = (int(value) for value in time.split(":"))
            require(label[:7] == month,"same printed month and time labels")
            yield i,label,h*3600+m*60+s


def dated_spans(path,grid,month,lattice):
    groups = defaultdict(list)
    ledger = []
    prior = None
    for (i,d,y,role,vector),(j,stamp,tick) in zip(samples(path,grid,month),timestamps(path,month),strict=True):
        require(i == j and int(stamp[-2:]) == d,"literal same row and clock")
        ledger.append([i,role])
        bucket = groups[stamp]
        if prior is not None:
            id_,date,clock,last,last_role,last_pred = prior
            if date == stamp and i == id_+1 and tick-clock == lattice and last_pred is not None and vector is not None:
                scope = last_role if last_role == role else "mixed_support"
                bucket.append((scope,last,y,last_pred,vector))
        prior = (i,stamp,tick,y,role,vector)
    return dict(groups),ledger


def rectangular_days(spans,duration):
    result = {}
    for day,links in spans.items():
        group = [r for r in links if r[0] == "rectangular"]
        if group:
            n = len(group)
            measured = sum((x+y)*duration/2 for _,x,y,_,_ in group)
            power = [sum((a[i]+b[i])*duration/2 for _,_,_,a,b in group) for i in range(3)]
            result[day] = n,measured,power
    return result


def check_daily_gain(data,gain,idx):
    mass = below = upto = Q(0)
    knot = False
    for _,watts,labs in data:
        w = labs[idx]
        require(w > 0,"valid energy-weight mass")
        mass += w
        value = gain*w
        knot |= value == watts
        if value > watts:
            below += w
        if value >= watts:
            upto += w
    require(knot and below*2 < mass <= upto*2,"independent lower weighted median for energy")


def absolute_integral(left,right,duration):
    if left*right >= 0:
        return abs(left+right)*duration/2
    zero = duration*(-left)/(right-left)
    require(0 < zero < duration,"literal change of sign within residual segment")
    return (abs(left)*zero + abs(right)*(duration-zero))/2


def evaluated(days,gains,scopes,duration,scale=None):
    result = {k:{} for k in scopes}
    for day,links in days.items():
        grouped = {k:[] for k in scopes}
        for scope,y,z,a,b in links:
            residuals = [(u*g-y,v*g-z) for u,v,g in zip(a,b,gains,strict=True)]
            for label in ("all",scope):
                grouped[label].append(((y+z)*duration/2,residuals))
        for scope,values in grouped.items():
            if not values:
                continue
            actual = sum(y for y,_ in values)
            signed = [sum((a+b)*duration/2 for a,b in col) for col in zip(*(p for _,p in values),strict=True)]
            bounds = []
            if scale is not None:
                for col in zip(*(p for _,p in values),strict=True):
                    terms = [absolute_integral(a,b,duration)*scale for a,b in col]
                    bounds.append((sum(x.__floor__() for x in terms),sum(x.__ceil__() for x in terms)))
            result[scope][day] = len(values),actual,signed,bounds
    return result


def audit(plan,source,lab,power,sparse,calendar,saved,marker):
    require(all(saved[k] == v for k,v in marker.items()) and saved["models"] == source["models"],"same frozen models")
    grid = matrix(BOOK,lab,power)
    restored = {}
    counts = Counter()
    for month,path in source["months"].items():
        a,ledger = dated_spans(OWNER/path,grid,month,plan["reading_spacing_s"])
        require(ledger == sparse["runs"][month]["ledger"],"literal row-by-row support identities")
        restored[month] = a
        counts["printed_rows"] += len(ledger)
    july,august = (restored[source[k]] for k in ("fit_month","score_month"))
    require(sorted(july) == calendar["july_dates"] and sorted(august) == calendar["august_dates"],"same printed date roster")
    fit = list(samples(OWNER/source["months"][source["fit_month"]],grid,source["fit_month"]))
    hours = Q(plan["reading_spacing_s"],3600)
    daily = rectangular_days(july,hours)
    models,cohorts = source["models"],plan["cohorts"]
    require(saved["calibration"].keys() == saved["full_calendar"].keys() == saved["summary"].keys()
            == set(plan["calibration_modes"]),"both registered calibration objectives")
    for mode,cards in saved["calibration"].items():
        require(cards.keys() == {FULL,*july},"all registered July roles")
        baseline = {k:saved["full_calendar"][mode]["energy_scores"][k]["leaders"] for k in cohorts}
        groups = {k:defaultdict(Counter) for k in cohorts}
        for omit,rec in cards.items():
            data = [v for k,v in daily.items() if k != omit]
            use = [r for r in fit if f"{source['fit_month']}-{r[1]:02d}" != omit]
            require(rec["july_energy_spans"] == sum(x[0] for x in data)
                    and rec["nonempty_july_energy_dates"] == len(data),"same July calibration scope")
            gains = [Q(rec["gains"][label]) for label in models]
            for i,gain in enumerate(gains):
                if mode == "point_power":
                    require(gain == Q(calendar["calibration"][omit]["gains"][models[i]]),"previous point gain recovered")
                    verify_gain(use,i,gain)
                else:
                    check_daily_gain(data,gain,i)
                counts["gain_certificates"] += 1
            scale = plan["integrated_absolute_error_units_per_Wh"] if omit == FULL else None
            tape = evaluated(august,gains,cohorts,hours,scale)
            for scope,days in tape.items():
                for omitted in (FULL,*august):
                    included = [d for d in days if d != omitted]
                    require(included,"nonempty scored span cohort after deletion")
                    errors = [sum(abs(p) for p in col) for col in zip(*(days[d][2] for d in included),strict=True)]
                    leaders = [m for m,e in zip(models,errors,strict=True) if e == min(errors)]
                    tag = "baseline"
                    if omit != FULL:
                        tag = "both" if omitted != FULL else "july_only"
                    elif omitted != FULL:
                        tag = "august_only"
                    counts["energy_cohort_scores"] += 1
                    recs = groups[scope][tag]
                    recs["cases"] += 1
                    recs["changed_leader_set"] += leaders != baseline[scope]
                    for m in models:
                        recs[f"leads_{m}"] += m in leaders
                    if omit != FULL or omitted != FULL:
                        continue
                    full = saved["full_calendar"][mode]
                    score = full["energy_scores"][scope]
                    require(leaders == score["leaders"] and score["dates"] == len(included)
                            and Q(score["energy_Wh"]) == sum(days[d][1] for d in included),"same full-calendar energy denominator")
                    for i,m in enumerate(models):
                        require(Q(score["mean_daily_absolute_energy_error_Wh"][m])*len(included) == errors[i]
                                and Q(score["signed_energy_error_Wh"][m]) == sum(days[d][2][i] for d in included),
                                "exact daily absolute and cumulative signed energy errors")
                    per_day = {day:{"spans":n,"observed_Wh":y,"signed_error_Wh":dict(zip(models,signed,strict=True))}
                               for day,(n,y,signed,_) in days.items()}
                    require(json.loads(encoded(per_day)) == full["per_date"][scope],"every matched date independently checked")
                    m = sum(r[0] for r in days.values())
                    observed_hours = m*hours
                    time = full["time_absolute"][scope]
                    require(time["matched_spans"] == m and Q(time["hours"]) == observed_hours,"exact duration across all paired spans")
                    intervals = {}
                    for i,model in enumerate(models):
                        span = [Q(sum(record[3][i][bound] for record in days.values()),scale)/observed_hours for bound in (0,1)]
                        require(list(map(Q,time["time_MAE_W"][model])) == span,"direct integration of absolute linear residual")
                        intervals[model] = span
                    require(time["possible_leaders"] == [m for m in intervals
                                                         if all(intervals[m][0] <= b[1] for b in intervals.values())],
                            "same leaders after exact directed integration")
                    counts["full_calendar_cohorts"] += 1
                    counts["literal_absolute_integrals"] += m*len(models)
        require(json.loads(encoded(groups)) == saved["summary"][mode],"all exact calendar-energy rank counts")
    require(counts["printed_rows"] == plan["expected_source_rows"],"complete printed-source roster")
    return {"status":"PASS","counts":dict(counts)}
