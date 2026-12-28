"""Independently verify the loss ties and the first-gain derivative at each tie."""

from bisect import bisect_left,bisect_right
from collections import Counter,defaultdict
from fractions import Fraction as Q

from audit_energy import check_daily_gain,dated_spans,evaluated,rectangular_days
from independent_tri import matrix,samples,verify_gain
from run_day_gain import BOOK,FULL,OWNER,require


class DayDifference:
    def __init__(self, rows, cap):
        self.rows = rows
        self.nominal = self.at(Q(0))
        changes = defaultdict(Q)
        slope = Q(0)
        for observed,winner,rival in rows:
            for prediction,sign in ((rival,1),(winner,-1)):
                slope += sign*observed*(1 if observed*(1-cap)>=prediction else -1)
                if observed:
                    turn = prediction/observed-1
                    if -cap < turn < cap:
                        changes[turn] += sign*2*observed
        self.vertices = [-cap,*sorted(changes)]
        self.values = [self.at(-cap)]
        self.slopes = [slope]
        for a,b in zip(self.vertices,self.vertices[1:]):
            self.values.append(self.values[-1]+self.slopes[-1]*(b-a))
            self.slopes.append(self.slopes[-1]+changes[b])

    def at(self, shift):
        return sum(abs(y*(1+shift)-rival)-abs(y*(1+shift)-winner) for y,winner,rival in self.rows)

    def affine(self,x,i):
        return self.values[i]+self.slopes[i]*(x-self.vertices[i])

    def best(self,radius):
        left = bisect_right(self.vertices,-radius)-1
        right = bisect_left(self.vertices,radius)-1
        # Slopes are taken just inside the two endpoints, on the side used
        # when the radius approaches its claimed value from the left.
        candidates = [(self.affine(-radius,left), self.slopes[left]),
                      (self.affine(radius,right), -self.slopes[right])]
        candidates.extend((self.values[i],Q(0)) for i in range(left+1,right+1))
        value,left_derivative = min(candidates)
        return self.nominal-value,left_derivative


def best_subset(days, radius, count):
    possibilities = [(*model.best(radius),label) for label,model in days.items()]
    selected = sorted(possibilities,key=lambda entry:(-entry[0],entry[1],entry[2]))[:count]
    return sum(a for a,_,_ in selected),sum(b for _,b,_ in selected)


def verify_threshold(days, count, cap, target, recorded):
    if recorded["status"] == "excluded_at_cap":
        gain,_ = best_subset(days,cap,count)
        require(gain<target and Q(recorded["unclosed_loss_gap_at_cap"])==target-gain,"same excluded gain range and residual gap")
        return None
    require(recorded["status"] == "tie","registered threshold outcome")
    r = Q(recorded["gain_halfwidth"])
    require(0<r<=cap,"tie halfwidth within registered support")
    gain,slope = best_subset(days,r,count)
    require(gain==target and slope>0,"independent first-tie witness with positive lower-side derivative")
    changes = {d:Q(x) for d,x in recorded["gain_errors_by_date"].items()}
    require(changes.keys()<=days.keys() and 0<len(changes)<=count and
            len(changes)==recorded["dates_affected"] and max(map(abs,changes.values()))==r and all(changes.values()),
            "admissible dated calibration perturbations")
    actual = sum((model.at(changes.get(d,0)) for d,model in days.items()))
    require(actual==0,"literal witness errors tie the two maps")
    return r


def comparisons(plan, rows, models, recorded, counts):
    total = sum(len(p) for p in rows.values())
    sums = [sum(abs(y-p[i]) for day in rows.values() for y,p in day) for i in range(len(models))]
    lead = min(range(len(models)),key=sums.__getitem__)
    require(recorded["scored_observations"]==total and recorded["scored_dates"]==len(rows) and
            recorded["leader"]==models[lead] and {m:Q(v) for m,v in recorded["nominal_MAE"].items()} ==
            {m:v/total for m,v in zip(models,sums,strict=True)},"same independent nominal cohort score")
    cap = Q(plan["drift_halfwidth_cap"])
    expected_models = set(models)-{models[lead]}
    require(set(recorded["comparisons"])==expected_models,"every alternative compared to the nominal leader")
    minima = defaultdict(dict)
    for rival,saved in recorded["comparisons"].items():
        idx = models.index(rival)
        inputs = {day:[(y,p[lead],p[idx]) for y,p in vals] for day,vals in rows.items()}
        days = {label:DayDifference(vals,cap) for label,vals in inputs.items()}
        common = {"all_scored_dates":DayDifference([v for vals in inputs.values() for v in vals],cap)}
        target = sums[idx]-sums[lead]
        require(target==Q(saved["nominal_total_loss_gap"])>0,"positive nominal alternative gap")
        thresholds = saved["thresholds"]
        require(set(thresholds)=={*plan["date_budgets"],"common_august"},"complete registered date budgets")
        for key,reported in thresholds.items():
            if key == "common_august":
                amount = verify_threshold(common,1,cap,target,reported)
            else:
                n = plan["date_budgets"][key]
                amount = verify_threshold(days,len(days) if n=="all" else min(n,len(days)),cap,target,reported)
            if amount is not None:
                minima[key][rival] = amount
            counts["exact_ties" if amount is not None else "excluded_at_cap"] += 1
        remaining = target
        fewest = None
        for i,improvement in enumerate(sorted((row.best(cap)[0] for row in days.values()),reverse=True),1):
            remaining -= improvement
            if remaining <= 0:
                fewest = i
                break
        require(fewest==saved["minimum_dates_for_any_tie_at_cap"],"independent minimum number of altered dates at the cap")
    require(set(recorded["first_tie"])=={*plan["date_budgets"],"common_august"},"complete first-tie summary")
    for label,result in recorded["first_tie"].items():
        best = min(minima[label].values(),default=None)
        wanted = sorted(m for m,g in minima[label].items() if g==best)
        given = result["gain_halfwidth"]
        require((None if given is None else Q(given))==best and sorted(result["rivals"])==wanted,"same earliest alternative and gain threshold")
    counts["scored_cohorts"] += 1


def reconstructed(energy_plan,source,lab,power,sparse,calendar,energy):
    grid = matrix(BOOK,lab,power)
    models = source["models"]
    fit,score = source["fit_month"],source["score_month"]
    books = {month:OWNER/path for month,path in source["months"].items()}
    parsed = {m:list(samples(books[m],grid,m)) for m in (fit,score)}
    for m,rows in parsed.items():
        require([[i,role] for i,_,_,role,_ in rows] == sparse["runs"][m]["ledger"],"independently matched support dispositions")
    point_g = [Q(calendar["calibration"][FULL]["gains"][m]) for m in models]
    for i,g in enumerate(point_g):
        verify_gain(parsed[fit],i,g)
    pools = {label:defaultdict(list) for label in ("all","rectangular","triangle_added")}
    for _,day,y,role,vector in parsed[score]:
        if vector is None:
            continue
        for label in ("all",role):
            pools[label][f"{score}-{day:02d}"].append((y,[g*p for g,p in zip(point_g,vector,strict=True)]))
    restored = {"instantaneous_point_gain":pools}
    july,_ = dated_spans(books[fit],grid,fit,energy_plan["reading_spacing_s"])
    august,_ = dated_spans(books[score],grid,score,energy_plan["reading_spacing_s"])
    duration = Q(energy_plan["reading_spacing_s"],3600)
    daily = rectangular_days(july,duration)
    for earlier,mode in (("point_power","daily_energy_point_gain"),("daily_energy","daily_energy_energy_gain")):
        gains = [Q(energy["calibration"][earlier][FULL]["gains"][m]) for m in models]
        if earlier == "point_power":
            require(gains==point_g,"same point-power calibration in both scores")
        else:
            for i,g in enumerate(gains):
                check_daily_gain(daily.values(),g,i)
        by_scope = evaluated(august,gains,energy_plan["cohorts"],duration)
        restored[mode] = {label:{date:[(actual,[actual+v for v in signed])] for date,(_,actual,signed,_) in rows.items()}
                          for label,rows in by_scope.items()}
    return restored,sum(map(len,parsed.values()))


def audit(plan,energy_plan,source,lab,power,sparse,calendar,energy,saved,marker):
    require(all(saved[k]==v for k,v in marker.items()) and source["models"]==saved["model_roster"],"same study and comparison roster")
    restored,n = reconstructed(energy_plan,source,lab,power,sparse,calendar,energy)
    require(n==energy_plan["expected_source_rows"],"complete July and August source roster")
    require(set(restored)==set(saved["analysis"])==set(plan["modes"]),"complete measurement objectives")
    counts = Counter()
    for mode,cards in restored.items():
        require(cards.keys()==saved["analysis"][mode].keys(),"same registered support cohorts")
        for label,rows in cards.items():
            result = saved["analysis"][mode][label]
            require(result["loss_units"] == ("W" if mode=="instantaneous_point_gain" else "Wh"),"same measurement units")
            comparisons(plan,rows,source["models"],result,counts)
    return {"status":"PASS","printed_source_rows":n,"counts":dict(counts)}
