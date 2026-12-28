"""Independent path-length and exact inequality audit."""

import argparse
import csv
from datetime import datetime, timedelta
from fractions import Fraction as Q
from itertools import pairwise
import json

from run import HERE, OWNER, bind, need, read, replay_input


def clock(text):
    return datetime.fromisoformat(text[6:10]+"-"+text[3:5]+"-"+text[:2]+"T"+text[11:])


def read_source(path, expected_header):
    with path.open(encoding="utf-8-sig", newline="") as file:
        rows = csv.reader(file)
        columns = next(rows)
        need(columns == expected_header, "independent header")
        names = ("time_stamp", "Gpoa", "Tmod", "Pdc", "Vdc", "Idc")
        selected = [columns.index(name) for name in names]
        result = []
        for row in rows:
            label, g, t, p, v, i = [row[col] for col in selected]
            result.append((clock(label), Q(g), Q(t), (Q(p), Q(v)*Q(i))))
    return result


def via_path_length(power, dp, margin):
    size = len(power)
    edges = []
    for i, value in enumerate(power):
        other = i ^ 1
        edges.append((i, other, (power[other]+dp)/(value-dp)))
        if i >= 2:
            edges += [(i-2, i, 1+margin), (i, i-2, 1/(1-margin))]
    output = []
    for origin in range(size):
        distances = [None]*size
        distances[origin] = Q(1)
        for _ in range(size-1):
            later = distances[:]
            for a, b, w in edges:
                if distances[a] is not None:
                    candidate = distances[a]*w
                    if later[b] is None or candidate < later[b]:
                        later[b] = candidate
            distances = later
        if any(distances[a]*w < distances[b] for a,b,w in edges):
            return None
        output.append(distances)
    return output


def light_bounds(mode, sample, coordinate, issue, dg):
    g, j = sample
    if mode == "samplewise_halfwidth":
        return g-coordinate, g+coordinate
    active = coordinate if (j == issue or j > issue and mode.startswith("step_")) else Q(0)
    adjusted = g*(1+active) if mode.endswith("_relative") else g+active
    return adjusted-dg, adjusted+dg


def exact_interval(mode, lights, temp, distance, power, issue, dg, dp, floor):
    if distance is None:
        return None, None, None, {("power_ratio_cycle",)}
    zero, one = [[light_bounds(mode, sample, x, issue, dg) for sample in enumerate_lights(lights)]
                 for x in (Q(0), Q(1))]
    conditions = []
    if mode.endswith("_relative"):
        conditions.append((Q(1), Q(2), ("nonnegative_center_multiplier",)))
    if mode == "samplewise_halfwidth":
        conditions.append((Q(0), Q(1), ("nonnegative_halfwidth",)))
    for j in range(len(lights)):
        conditions.append((zero[j][1]-floor, one[j][1]-floor, ("positive_light_support", j)))
    for i, p in enumerate(power):
        for j, target in enumerate(power):
            ratio = (target-dp)*temp[i//2][0]/((p+dp)*temp[j//2][1]*distance[i][j])
            conditions.append((zero[j//2][1]-ratio*zero[i//2][0], one[j//2][1]-ratio*one[i//2][0],
                               ("linear_lower", i, j)))
            conditions.append((zero[j//2][1]-ratio*floor, one[j//2][1]-ratio*floor,
                               ("irradiance_floor", i, j)))
    lower = upper = None
    lower_labels, upper_labels, obstructions = set(), set(), set()
    for c0, c1, certificate in conditions:
        change = c1-c0
        if change > 0:
            root = -c0/change
            if lower is None or root > lower:
                lower, lower_labels = root, set()
            if root == lower:
                lower_labels.add(certificate)
        elif change < 0:
            root = -c0/change
            if upper is None or root < upper:
                upper, upper_labels = root, set()
            if root == upper:
                upper_labels.add(certificate)
        elif c0 < 0:
            obstructions.add(certificate)
    feasible = not obstructions and (lower is None or upper is None or lower <= upper)
    return [lower, upper] if feasible else None, (lower, lower_labels), (upper, upper_labels), obstructions


def enumerate_lights(lights):
    return [(g, j) for j, g in enumerate(lights)]


def check_assignment(rows, samples, factors, mode, value, issue, dp, dg, floor, margin):
    previous = None
    for j, (row, sample, (a,b)) in enumerate(zip(rows, samples, factors, strict=True)):
        _, light, _, powers = sample
        g, f = Q(row["irradiance_W_m2"]), Q(row["thermal_factor"])
        lo, hi = light_bounds(mode, (light, j), value, issue, dg)
        need(max(floor,lo) <= g <= hi and a <= f <= b, "attained optical and thermal assignment")
        scales = list(map(Q, row["scales"]))
        retrieved = list(map(Q, row["powers_W"]))
        need(len(scales) == len(retrieved) == 2 and
             all(s > 0 and s*g*f == p and abs(p-recorded) <= dp
                 for s,p,recorded in zip(scales,retrieved,powers,strict=True)), "shared denominator and DC boxes")
        if previous is not None:
            need(all(1-margin <= new/old <= 1+margin for new,old in zip(scales,previous,strict=True)),
                 "one linked sample assignment")
        previous = scales
    return len(rows)


def parse_box(values):
    return None if values is None else [Q(x) if x is not None else None for x in values]


def accepts(box, x):
    if box is None:
        return False
    low, high = box
    return (low is None or low <= x) and (high is None or x <= high)


def meet(boxes):
    if None in boxes:
        return None
    lows = [box[0] for box in boxes if box[0] is not None]
    highs = [box[1] for box in boxes if box[1] is not None]
    if lows and highs and max(lows)>min(highs):
        return None
    return [max(lows) if lows else None, min(highs) if highs else None]


def audit(plan, data, pin):
    _, path, header = bind(plan)
    samples = read_source(path, header)
    need(data["freeze_sha256"] == pin and data["study"] == plan["study"] and
         data["source_rows"] == len(samples) == plan["source_rows"], "source and study identity")
    parent = read(OWNER / plan["discovery_result"])["both_channels"]
    discovery = [p["rows"][1] for p in parent]
    controls = [i for i, r in enumerate(samples) if r[0].strftime("%Y-%m") == plan["calendar_control_month"] and
                r[0].strftime("%H:%M:%S") == plan["clock_label"]]
    expected = [(i,k) for rows,k in ((discovery, "discovery"), (controls, "june_control")) for i in rows]
    dp,dg,dt,floor,margin = [Q(plan[k]) for k in ("power_halfwidth_W", "registered_irradiance_halfwidth_W_m2",
                                      "temperature_halfwidth_K", "minimum_adjusted_irradiance_W_m2", "maximum_scale_step_fraction")]
    times = plan["offsets_from_issue_in_labels"]
    issue = times.index(0)
    checked, assignment_rows, refusal_count = 0, 0, 0
    enumerated, factors_by_issue = {}, {}
    for row, (idx, group) in zip(data["episodes"], expected, strict=True):
        label = samples[idx][0]
        need((idx, group, label.isoformat()) == (row["issue_source_row"], row["cohort"], row["issue_label"]),
             "separate August and June cohorts")
        local = [samples[idx+j] for j in times]
        need(all(s[0]-label == timedelta(seconds=plan["label_period_s"]*j) and s[0].date() == label.date()
                 for s,j in zip(local,times,strict=True)),"original label cadence")
        refusal = ("irradiance_support" if any(n[1] < dg+floor for n in local) else
                   "nonpositive_power_box" if any(min(n[3]) <= dp for n in local) else None)
        need(row["support_refusal"] == refusal, "same support refusal")
        if refusal:
            need(group != "discovery" and row["arms"] == {}, "unscored controls kept")
            refusal_count += 1
            continue
        power = [p for n in local for p in n[3]]
        matrix = via_path_length(power, dp, margin)
        for tag, gamma in plan["gamma_arms_per_K"].items():
            t_factors = []
            for _, _, t, _ in local:
                endpoints = [(t+d-25)*Q(c) for d in (-dt, dt) for c in gamma]
                t_factors.append((1+min(endpoints),1+max(endpoints)))
            for mode in plan["forms"]:
                allowed, left, right, blockers = exact_interval(mode, [n[1] for n in local], t_factors,
                                                                  matrix, power, issue, dg, dp, floor)
                arm = row["arms"][tag][mode]
                need(parse_box(arm["interval"]) == allowed, "independent exact correction interval")
                for proof, bound in ((arm["tight_lower"], left), (arm["tight_upper"], right)):
                    if bound is None or bound[0] is None:
                        need(proof is None, "unbounded direction retained")
                    else:
                        need(Q(proof[0]) == bound[0] and tuple(proof[1]) in bound[1], "active inequality witness")
                if blockers:
                    need(tuple(arm["constant_refusal"]) in blockers, "constant obstruction")
                else:
                    need(arm["constant_refusal"] is None, "no spurious obstruction")
                if mode == "samplewise_halfwidth" and allowed is not None:
                    assignment_rows += check_assignment(arm["minimum_assignment"], local, t_factors, mode,
                                                        allowed[0], issue, dp, dg, floor, margin)
                enumerated[tag, mode, idx] = allowed
                checked += 1
            factors_by_issue[tag, idx] = (local, t_factors)

    for tag in plan["gamma_arms_per_K"]:
        for mode in plan["forms"]:
            raw = data["aggregates"][tag][mode]
            first = [(i, enumerated[tag,mode,i]) for i in discovery]
            second = [(i, enumerated[tag,mode,i]) for i in controls if (tag,mode,i) in enumerated]
            original = dg if mode == "samplewise_halfwidth" else Q(0)
            need(parse_box(raw["all_discoveries"]) == meet([x for _,x in first]) and
                 parse_box(raw["all_discoveries_and_admitted_june_controls"]) == meet([x for _,x in first+second]),
                 "common optical parameter feasibility")
            for suffix, entries in (("discoveries", first), ("june_controls", second)):
                need(raw["individually_compatible_"+suffix] == sum(x is not None for _,x in entries) and
                     raw["registered_baseline_"+suffix] == sum(accepts(x, original) for _,x in entries),
                     "coverage denominator and baseline")
            if mode == "samplewise_halfwidth":
                continue
            endpoints = sorted({Q(0), *(z for _,v in first if v is not None for z in v if z is not None)})
            tested = endpoints + [(a+b)/2 for a,b in pairwise(endpoints)]
            best = min(tested, key=lambda value: (-sum(accepts(box,value) for _,box in first), abs(value), value))
            need(Q(raw["best_common_parameter_from_discovery"]) == best, "independent maximum simultaneous coverage")
            covered = []
            for group, entries in (("discovery", first), ("june_control", second)):
                expected_indices = [i for i,x in entries if accepts(x,best)]
                need(raw[f"covered_{group}_rows"] == expected_indices, "August-selected transfer coverage")
                covered.extend(expected_indices)
            need(set(raw["selected_assignments"]) == {str(i) for i in covered}, "all covered sample assignments")
            for i in covered:
                local, factors = factors_by_issue[tag,i]
                assignment_rows += check_assignment(raw["selected_assignments"][str(i)], local, factors, mode,
                                                    best, issue, dp, dg, floor, margin)
    return {"episode_model_intervals": checked, "independent_sample_assignment_rows": assignment_rows,
            "calendar_controls_refused": refusal_count, "discovery_episodes": len(discovery)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    result = replay_input(plan, args.freeze_sha256, args.study_sha256)
    print(json.dumps(audit(plan, result, args.freeze_sha256), sort_keys=True))
