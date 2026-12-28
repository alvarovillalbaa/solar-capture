"""Transport the origin power discrepancy and score on a fixed grid."""

from collections import defaultdict
from fractions import Fraction as Q


def corrected(model, origin_model, measured_origin, family, weight):
    error = measured_origin-origin_model
    if family == "additive":
        return model+weight*error
    if family == "relative_scale":
        if origin_model <= 0:
            raise ValueError("relative correction needs positive origin power")
        return model*(1+weight*error/origin_model)
    raise ValueError("unknown correction family")


def ticks(power, unit):
    return round(max(Q(0),power)*unit)


def select(frames, families, weights, unit):
    rows = []
    for family in families:
        for weight in weights:
            errors = [ticks(corrected(row[3]["profile"],row[1],row[2],family,weight),unit)-ticks(row[4],unit)
                      for row in frames]
            rows.append({"family":family,"weight":weight,"absolute_error_total_mW":sum(map(abs,errors))})
    best = min(rows,key=lambda r:(r["absolute_error_total_mW"],r["weight"],families.index(r["family"])))
    return rows,best


def metrics(values, unit):
    n = len(values)
    return {"links":n,"mae_W":Q(sum(map(abs,values)),n*unit),"bias_W":Q(sum(values),n*unit),
            "maximum_absolute_W":Q(max(map(abs,values)),unit)}


def by_view(frames, view, selected, unit):
    family, weight = selected["family"], selected["weight"]
    errors = defaultdict(list)
    clips = defaultdict(int)
    days = defaultdict(list)
    tape = []
    for label, start, measured, centers, actual in frames:
        base = centers[view]
        values = {"absolute":base,"selected":corrected(base,start,measured,family,weight),
                  "full_additive":corrected(base,start,measured,"additive",Q(1)),
                  "full_relative":corrected(base,start,measured,"relative_scale",Q(1)),
                  "persistence":measured}
        target = ticks(actual,unit)
        day = label[:10]
        packed = {}
        for tag,power in values.items():
            clips[tag] += power < 0
            e = ticks(power,unit)-target
            errors[tag].append(e)
            packed[tag] = e
        days[day].append(packed)
        tape.append([label,packed])
    daily = {}
    for control in ("absolute","persistence"):
        wins = {k:0 for k in ("better","equal","worse")}
        for values in days.values():
            difference = sum(abs(e["selected"])-abs(e[control]) for e in values)
            wins["better" if difference<0 else "worse" if difference>0 else "equal"] += 1
        daily[control] = wins
    return {"arms":{k:metrics(v,unit) for k,v in errors.items()},"negative_powers_clamped":dict(clips),
            "daily_selected_vs":daily}, tape
