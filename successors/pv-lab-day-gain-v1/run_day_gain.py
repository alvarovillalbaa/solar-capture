"""Certify first ranking ties under date-correlated reference gain error."""

import argparse
from bisect import bisect_right
from collections import defaultdict
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-lab-daily-energy-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/pv-lab-daily-energy-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0,str(PARENT))
import run_energy as parent
from run_energy import BOOK,FULL,card,digest,encoded,load,read_grid,records,require,save,screen


def bind():
    plan = load(HERE / "protocol.json")
    receipt = load(RECEIPT)
    pin = plan["daily_energy_receipt_sha256"]
    require(pin == digest(RECEIPT) and receipt["exact_replay"] and receipt["gitless"] and
            receipt["status"] == receipt["independent_audit"]["status"] == "PASS", "verified matched energy and calendar baseline")
    paths = receipt["files_sha256"] | {str(RECEIPT.relative_to(OWNER)):pin}
    for path,want in paths.items():
        src = OWNER / path
        require(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == want,"confined exact calibration inputs")
    energy_plan,source,lab,power,sparse,calendar,prior = parent.bind()
    before = parent.OUT / "study.json"
    require(load(parent.FREEZE)==prior and digest(parent.FREEZE)==receipt["freeze_sha256"] and
            digest(before)==receipt["study_sha256"],"same certified point and energy outcomes")
    files = ("README.md","protocol.json","run_day_gain.py","audit_day_gain.py")
    method = {"study":plan["study"], "source_sha256":paths,"files_sha256":{n:digest(HERE/n) for n in files}}
    return plan,energy_plan,source,lab,power,sparse,calendar,load(before),method


class Ray:
    def __init__(self, rows, direction, cap):
        self.direction = direction
        jumps = defaultdict(Q)
        slope = Q(0)
        for actual,leader,rival in rows:
            speed = direction*actual
            for prediction,weight in ((leader,1),(rival,-1)):
                residual = actual-prediction
                slope += weight*(speed if residual>0 else -speed if residual<0 else abs(speed))
                if speed:
                    kink = -residual/speed
                    if 0 < kink <= cap:
                        jumps[kink] += weight*2*abs(speed)
        self.knots,self.values,self.slopes,self.peaks = [Q(0)],[Q(0)],[slope],[(Q(0),Q(0))]
        for knot,jump in sorted(jumps.items()):
            value = self.values[-1]+self.slopes[-1]*(knot-self.knots[-1])
            self.knots.append(knot)
            self.values.append(value)
            self.slopes.append(self.slopes[-1]+jump)
            self.peaks.append(max(self.peaks[-1],(value,-knot)))

    def segment(self, x):
        return bisect_right(self.knots,x)-1

    def choice(self, radius):
        i = self.segment(radius)
        value = self.values[i]+self.slopes[i]*(radius-self.knots[i])
        best,negative_argument = max(self.peaks[i],(value,-radius))
        return best,-self.direction*negative_argument

    def lines(self, left):
        i = self.segment(left)
        slope = self.slopes[i]
        return (Q(0),self.peaks[i][0]),(slope,self.values[i]-slope*self.knots[i])


def best_at(rays, radius, count):
    choices = []
    for day,branches in rays.items():
        benefit,shift = max((b.choice(radius) for b in branches),key=lambda p:(p[0],-abs(p[1]),p[1]))
        choices.append((benefit,day,shift))
    choices.sort(key=lambda c:(-c[0],c[1]))
    return sum(a for a,_,_ in choices[:count]),choices[:count]


def first_tie(rays, knots, count, gap):
    cap = knots[-1]
    benefit,_ = best_at(rays,cap,count)
    if benefit < gap:
        return {"status":"excluded_at_cap","unclosed_loss_gap_at_cap":gap-benefit}
    lo,hi = 0,len(knots)-1
    while hi-lo > 1:
        i = (lo+hi)//2
        if best_at(rays,knots[i],count)[0] >= gap:
            hi = i
        else:
            lo = i
    left,radius = knots[lo],knots[hi]
    choices = [[line for branch in branches for line in branch.lines(left)] for branches in rays.values()]
    while True:
        lines = [max(group,key=lambda q:(q[0]*radius+q[1],q[0])) for group in choices]
        active = sorted(lines,key=lambda q:(q[0]*radius+q[1],q[0]),reverse=True)[:count]
        slope,intercept = map(sum,zip(*active,strict=True))
        amount = slope*radius+intercept
        if amount == gap:
            break
        require(slope>0 and amount>gap,"active affine sum crosses from above")
        new = (gap-intercept)/slope
        require(left<new<radius,"strict descending affine intersection inside one event interval")
        radius = new
    total,witness = best_at(rays,radius,count)
    require(total==gap,"exact realized loss tie at the registered drift halfwidth")
    return {"status":"tie","gain_halfwidth":radius,"gain_errors_by_date":{d:g for _,d,g in witness if g},
            "dates_affected":sum(bool(g) for _,_,g in witness)}


def ties(rows, leader, rival, plan):
    pairs = {day:[(y,p[leader],p[rival]) for y,p in points] for day,points in rows.items()}
    nominal = sum(abs(y-b)-abs(y-a) for points in pairs.values() for y,a,b in points)
    require(nominal>0,"unique nominal winner compared to a strictly worse rival")
    cap = Q(plan["drift_halfwidth_cap"])

    def branches(p):
        return tuple(Ray(p,d,cap) for d in (-1,1))

    days = {day:branches(points) for day,points in pairs.items()}
    common = {"all_scored_dates":branches([p for points in pairs.values() for p in points])}
    knots = sorted({cap}|{x for branches in days.values() for ray in branches for x in ray.knots})
    results = {label:first_tie(days,knots,len(days) if k=="all" else min(k,len(days)),nominal)
               for label,k in plan["date_budgets"].items()}
    results["common_august"] = first_tie(common,knots,1,nominal)
    _,offers = best_at(days,cap,len(days))
    reduced = Q(0)
    least = None
    for k,(benefit,_,_) in enumerate(offers,1):
        reduced += benefit
        if reduced >= nominal:
            least = k
            break
    return {"nominal_total_loss_gap":nominal,"minimum_dates_for_any_tie_at_cap":least,"thresholds":results}


def cohort(plan, rows, models, reference, units):
    total = sum(len(v) for v in rows.values())
    loss = [sum(abs(y-p[i]) for points in rows.values() for y,p in points) for i in range(len(models))]
    scores = {model:m/total for model,m in zip(models,loss,strict=True)}
    require(scores=={m:Q(v) for m,v in reference.items()},"same exact unperturbed MAE")
    best = min(range(len(models)),key=loss.__getitem__)
    rivals = {model:ties(rows,best,i,plan) for i,model in enumerate(models) if i!=best}
    first = {}
    for label in (*plan["date_budgets"],"common_august"):
        possible = {r:data["thresholds"][label]["gain_halfwidth"] for r,data in rivals.items()
                    if data["thresholds"][label]["status"]=="tie"}
        earliest = min(possible.values()) if possible else None
        first[label] = {"gain_halfwidth":earliest,"rivals":[r for r,g in possible.items() if g==earliest]}
    return {"scored_observations":total,"scored_dates":len(rows),"loss_units":units,"leader":models[best],
            "nominal_MAE":scores,"comparisons":rivals,"first_tie":first}


def build(plan,energy_plan,source,lab,power,sparse,calendar,energy,marker):
    month = source["score_month"]
    grid = read_grid(BOOK,power["workbook_sheet"],lab["matrix_cells"],lab["published_blank_cells"])
    points = screen(records(OWNER/source["months"][month],month),grid,card(power))
    require([[i,role] for i,_,role,_,_ in points] == sparse["runs"][month]["ledger"],"same August support screen")
    models = source["models"]
    gain = [Q(calendar["calibration"][FULL]["gains"][m]) for m in models]
    groups = {role:defaultdict(list) for role in ("all","rectangular","triangle_added")}
    for _,stamp,role,y,predicted in points:
        if predicted is None:
            continue
        row = y,[g*p for g,p in zip(gain,predicted,strict=True)]
        for name in ("all",role):
            groups[name][stamp.date().isoformat()].append(row)
    cards = calendar["evaluations"][FULL][FULL]
    result = {"instantaneous_point_gain":{label:cohort(plan,rows,models,cards[label]["MAE_W"],"W") for label,rows in groups.items()}}
    for earlier,mode in (("point_power","daily_energy_point_gain"),("daily_energy","daily_energy_energy_gain")):
        baseline = energy["full_calendar"][earlier]
        result[mode] = {}
        require(set(baseline["per_date"]) == set(energy_plan["cohorts"]),"complete matched-span cohort roster")
        for label,days in baseline["per_date"].items():
            rows = {d:[(Q(item["observed_Wh"]),[Q(item["observed_Wh"])+Q(item["signed_error_Wh"][m]) for m in models])]
                    for d,item in days.items()}
            score = baseline["energy_scores"][label]["mean_daily_absolute_energy_error_Wh"]
            result[mode][label] = cohort(plan,rows,models,score,"Wh")
    require(set(result)==set(plan["modes"]),"same registered measurement comparisons")
    return marker | {"model_roster":models,"analysis":result}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs,method = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh PV date gain study")
        save(FREEZE,method)
        print(digest(FREEZE))
        return
    require(load(FREEZE)==method and digest(FREEZE)==args.freeze_sha256,"pinned PV date gain method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first,study = OUT/"first-attempt.json",OUT/"study.json"
    if args.action == "capture":
        OUT.mkdir()
        save(first,marker)
        save(study,build(*inputs,marker))
        print(digest(study))
        return
    require(load(first)==marker and digest(study)==args.study_sha256,"pinned PV date gain outcome")
    if args.action == "replay":
        require(study.read_bytes()==encoded(build(*inputs,marker)),"byte-identical date gain replay")
        print(args.study_sha256)
    else:
        from audit_day_gain import audit
        proof = audit(*inputs,load(study),marker)
        sys.stdout.buffer.write(encoded(proof | {"study_sha256":args.study_sha256}))


if __name__ == "__main__":
    main()
