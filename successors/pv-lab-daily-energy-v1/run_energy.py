"""Compare matched-span energy under point-power and daily-energy calibration."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-lab-calendar-stability-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/pv-lab-calendar-stability-verification.json"
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"

sys.path.insert(0,str(PARENT))
import run_calendar as parent
from run_calendar import BOOK,FULL,card,digest,encoded,gain_fit,load,read_grid,records,require,save,screen


def bind():
    plan = load(HERE/"protocol.json")
    receipt = load(RECEIPT)
    pin = plan["calendar_verification_sha256"]
    require(pin == digest(RECEIPT) and receipt["exact_replay"] and
            receipt["status"] == receipt["independent_audit"]["status"] == "PASS","verified calendar source")
    sources = receipt["files_sha256"] | {str(RECEIPT.relative_to(OWNER)):pin}
    for path,expected in sources.items():
        src = OWNER/path
        require(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == expected,"confined verified input")
    source,lab,power,sparse,_,method = parent.bind()
    before = PARENT/"results/study.json"
    require(load(PARENT/"freeze.json") == method and digest(PARENT/"freeze.json") == receipt["freeze_sha256"]
            and digest(before) == receipt["study_sha256"],"same audited gains and calendars")
    files = ("README.md","protocol.json","run_energy.py","audit_energy.py")
    freeze = {"study":plan["study"],"source_sha256":sources,"files_sha256":{n:digest(HERE/n) for n in files}}
    return plan,source,lab,power,sparse,load(before),freeze


def make_spans(points, seconds):
    roster = defaultdict(list)
    for address,stamp,role,y,p in points:
        day = stamp.date().isoformat()
        roster[day].append((address,stamp,role,y,p))
    spans = {}
    for day,rows in sorted(roster.items()):
        spans[day] = items = []
        for (i,t,s,x,a),(j,u,h,y,b) in pairwise(rows):
            delta = u-t
            elapsed = delta.days*86400+delta.seconds+Q(delta.microseconds,1000000)
            if j != i+1 or elapsed != seconds or a is None or b is None:
                continue
            role = s if s == h else "mixed_support"
            items.append((role,seconds*Q(1,3600),x,y,a,b))
    return spans


def day_totals(spans,cohorts,n):
    result = {}
    for day,edges in spans.items():
        columns = {role:[0,Q(0),[Q(0)]*n] for role in cohorts}
        for role,h,x,y,a,b in edges:
            measured = (x+y)*h/2
            model = [(u+v)*h/2 for u,v in zip(a,b,strict=True)]
            for label in ("all",role):
                entry = columns[label]
                entry[0] += 1
                entry[1] += measured
                entry[2] = [m+p for m,p in zip(entry[2],model,strict=True)]
        result[day] = columns
    return result


def energy_gains(daily,n):
    gain = []
    for i in range(n):
        opts = [(value,model[i]) for edges,value,model in daily if edges]
        require(opts and all(model > 0 for _,model in opts),"positive paired July predicted energy")
        gain.append(gain_fit(opts))
    return gain


def day_scores(totals,cohorts,models,gains):
    modes = {}
    for role in cohorts:
        days = {day:card[role] for day,card in totals.items() if card[role][0]}
        residuals = {day:[p*g-y for p,g in zip(predicted,gains,strict=True)] for day,(_,y,predicted) in days.items()}
        signed = [sum(col) for col in zip(*residuals.values(),strict=True)] if days else []
        absolute = [sum(map(abs,col)) for col in zip(*residuals.values(),strict=True)] if days else []
        measured = sum(y for _,y,_ in days.values())
        modes[role] = {"days":days,"residuals":residuals,"signed":signed,"absolute":absolute,"energy":measured}
    return modes


def score_one(series,removed,models):
    days,residuals = series["days"],series["residuals"]
    count = len(days)-(removed in days)
    if not count:
        return {"dates":0,"energy_Wh":Q(0),"mean_daily_absolute_energy_error_Wh":{},
                "signed_energy_error_Wh":{},"leaders":[]}
    losses = series["absolute"]
    signed = series["signed"]
    measured = series["energy"]
    if removed in days:
        residual = residuals[removed]
        losses = [a-abs(b) for a,b in zip(losses,residual,strict=True)]
        signed = [a-b for a,b in zip(signed,residual,strict=True)]
        measured -= days[removed][1]
    return {"dates":count,"energy_Wh":measured,
            "mean_daily_absolute_energy_error_Wh":{m:p/count for m,p in zip(models,losses,strict=True)},
            "signed_energy_error_Wh":dict(zip(models,signed,strict=True)),
            "leaders":[m for m,p in zip(models,losses,strict=True) if p == min(losses)]}


def time_absolute(plan,spans,cohorts,models,gains):
    scale = plan["integrated_absolute_error_units_per_Wh"]
    totals = {role:[0,[[0,0] for _ in models]] for role in cohorts}
    for day in spans.values():
        for role, h, x, y, a, b in day:
            for label in ("all",role):
                totals[label][0] += 1
            for i,(p,q,gain) in enumerate(zip(a,b,gains,strict=True)):
                u,v = p*gain-x,q*gain-y
                integral = h*(u*u+v*v)/(2*(abs(u)+abs(v))) if u*v < 0 else h*(abs(u)+abs(v))/2
                ticks = integral*scale
                for label in ("all",role):
                    totals[label][1][i][0] += ticks.__floor__()
                    totals[label][1][i][1] += ticks.__ceil__()
    result = {}
    for role,(n,values) in totals.items():
        hours = Q(n*plan["reading_spacing_s"],3600)
        ranges = {m:[Q(x,scale)/hours for x in bounds] for m,bounds in zip(models,values,strict=True)} if n else {}
        possible = [m for m in ranges if all(ranges[m][0] <= r[1] for r in ranges.values())]
        result[role] = {"matched_spans":n,"hours":hours,"time_MAE_W":ranges,"possible_leaders":possible}
    return result


def aggregate(cohorts,models,by_role):
    result = {}
    for role in cohorts:
        baseline = by_role[FULL][FULL][role]["leaders"]
        stats = {}
        for july,dates in by_role.items():
            for august,cards in dates.items():
                score = cards[role]
                require(score["dates"] > 0,"scored nonempty registered span cohort")
                key = "baseline" if july == FULL and august == FULL else (
                    "july_only" if august == FULL else "august_only" if july == FULL else "both")
                row = stats.setdefault(key,Counter())
                row["cases"] += 1
                row["changed_leader_set"] += score["leaders"] != baseline
                for model in models:
                    row[f"leads_{model}"] += model in score["leaders"]
        result[role] = stats
    return result


def build(plan,source,lab,power,sparse,calendar,marker):
    matrix = read_grid(BOOK,power["workbook_sheet"],lab["matrix_cells"],lab["published_blank_cells"])
    spans = {}
    rows = 0
    for month,path in source["months"].items():
        points = screen(records(OWNER/path,month),matrix,card(power))
        require([[i,role] for i,_,role,_,_ in points] == sparse["runs"][month]["ledger"],"same printed dated dispositions")
        rows += len(points)
        spans[month] = make_spans(points,plan["reading_spacing_s"])
    require(rows == plan["expected_source_rows"],"complete printed row roster")
    july,august = (spans[source[k]] for k in ("fit_month","score_month"))
    require(list(july) == calendar["july_dates"] and list(august) == calendar["august_dates"],"same full dated calendars")
    models,cohorts = source["models"],plan["cohorts"]
    j,a = (day_totals(x,cohorts,len(models)) for x in (july,august))
    calibrations,baselines,summaries = {},{},{}
    for mode in plan["calibration_modes"]:
        cal = calibrations[mode] = {}
        evaluates = {}
        for omit in (FULL,*july):
            training = [j[day]["rectangular"] for day in j if day != omit]
            gains = ([Q(calendar["calibration"][omit]["gains"][m]) for m in models] if mode == "point_power"
                     else energy_gains(training,len(models)))
            cal[omit] = {"gains":dict(zip(models,gains,strict=True)),
                         "nonempty_july_energy_dates":sum(t[0] > 0 for t in training),
                         "july_energy_spans":sum(t[0] for t in training)}
            series = day_scores(a,cohorts,models,gains)
            evaluates[omit] = {excluded:{k:score_one(series[k],excluded,models) for k in cohorts}
                               for excluded in (FULL,*august)}
            if omit == FULL:
                base = evaluates[omit][FULL]
                baselines[mode] = {"energy_scores":base,"time_absolute":time_absolute(plan,august,cohorts,models,gains),
                   "per_date":{k:{day:{"spans":v[0],"observed_Wh":v[1],
                                       "signed_error_Wh":dict(zip(models,series[k]["residuals"][day],strict=True))}
                                 for day,v in series[k]["days"].items()} for k in cohorts}}
        require(len(evaluates) == plan["expected_fit_roles"]
                and all(len(r) == plan["expected_evaluation_roles_per_fit"] for r in evaluates.values()),"complete deletion grid")
        summaries[mode] = aggregate(cohorts,models,evaluates)
    return marker | {"models":models,"calibration":calibrations,"full_calendar":baselines,"summary":summaries}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs,method = bind()
    if args.action == "seal":
        require(not OUT.exists(),"fresh PV energy study")
        save(FREEZE,method)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256,"pinned PV energy method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first,study = OUT/"first-attempt.json",OUT/"study.json"
    if args.action == "capture":
        OUT.mkdir()
        save(first,marker)
        payload = encoded(build(*inputs,marker))
        with study.open("xb") as file:
            file.write(payload)
        print(digest(study))
        return
    require(load(first) == marker and digest(study) == args.study_sha256,"pinned PV energy outcome")
    if args.action == "replay":
        require(study.read_bytes() == encoded(build(*inputs,marker)),"byte-identical PV energy replay")
        print(args.study_sha256)
    else:
        from audit_energy import audit
        proof = audit(*inputs,load(study),marker)
        sys.stdout.buffer.write(encoded(proof | {"study_sha256":args.study_sha256}))


if __name__ == "__main__":
    main()
