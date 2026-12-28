"""Rebuild signed margins and point coverage from independent archive reads."""

from collections import defaultdict
import csv
from datetime import datetime, timedelta
from decimal import Decimal
from fractions import Fraction as Q
from hashlib import sha256
import json

from run import HERE, archive, bind, digest, encode, load, require


def rebuild(plan, bound, data):
    _, old_plan, previous = bound
    measurements, clock_bins = {}, defaultdict(list)
    by_row = []
    with data.path.open(newline="", encoding="utf-8-sig") as source:
        for row in csv.DictReader(source, strict=True):
            day, month, year = map(int, row["time_stamp"].split()[0].split("-"))
            stamp = datetime(year, month, day, *map(int, row["time_stamp"].split()[1].split(":")))
            token = row["Gpoa"].strip()
            irradiance = None if token.lower() in ("", "na", "nan", "inf", "+inf", "-inf", "infinity", "-infinity") else Q(Decimal(token))
            power = Q(Decimal(row["Pdc"]))
            by_row.append((stamp, irradiance, power))
            if irradiance is not None and data.support[0] <= irradiance <= data.support[1]:
                measurements[stamp] = irradiance
                if old_plan["profile_start"] <= stamp.date().isoformat() < old_plan["selection_start"]:
                    clock_bins[stamp.time()].append(irradiance)
    profile = {}
    for time, light in clock_bins.items():
        if len(light) >= old_plan["minimum_bin_observations"]:
            ordered = sorted(light)
            profile[time] = (ordered[len(light) // 2] + ordered[(len(light) - 1) // 2]) / 2
    lag = timedelta(seconds=data.seconds)
    level_weight, slope_weight = (Q(previous["selected_parameters"][k]) for k in ("level_weight", "slope_weight"))
    frames = []
    for (left, right), temp in zip(data.selected, data.temperatures, strict=True):
        origin, light, origin_power = by_row[left.source_row]
        ending, end_light, actual = by_row[right.source_row]
        require(ending - origin == lag and origin.date() == ending.date() and light == left.G and end_light == right.G,
                "same raw origin and ending rows")
        prior = origin - lag
        has_prior = prior.date() == origin.date() and prior in measurements
        ramp = 1 + abs(light - measurements[prior]) / plan["ramp_scale_W_m2"] if has_prior else Q(1)
        prediction = light
        if has_prior and all(s.time() in profile for s in (prior, origin, ending)):
            now = light - profile[origin.time()]
            earlier = measurements[prior] - profile[prior.time()]
            estimate = profile[ending.time()] + level_weight * now + slope_weight * (now - earlier)
            prediction = sorted((data.support[0], estimate, data.support[1]))[1]
        gain = prediction / 1000 if prediction > 125 else prediction**2 / 125000
        center = gain * (1 + data.gamma * (temp - 25)) * data.scale
        frames.append((right.source_row, ending.date().isoformat(), center, origin_power, ramp, actual))
    return frames


def arm_values(arm, frame):
    _, _, profile, persistence, ramp, actual = frame
    return (persistence if arm == "measured_dc_day" else profile), (ramp if arm == "profile_ramp_day" else Q(1)), actual


def audit_arm(plan, arm, july, august, card, reports):
    maxima = defaultdict(list)
    for frame in july:
        key = str(frame[0]) if arm == "profile_point" else frame[1]
        forecast, size, target = arm_values(arm, frame)
        maxima[key].append(max(Q(0), (forecast - target) / size))
    scores = {key: max(obs) for key, obs in maxima.items()}
    ratio = Q(plan["coverage_target"])
    rank = ((len(scores) + 1) * ratio.numerator + ratio.denominator - 1) // ratio.denominator
    value = sorted(scores.values())[rank - 1] if rank <= len(scores) else None
    require(encode({"units": len(scores), "rank": rank, "quantile_W": value, "unit_maxima_W": scores})
            == encode(card), f"all July calibration scores {arm}")
    observed_days = defaultdict(list)
    tape = sha256()
    for frame in august:
        forecast, weight, actual = arm_values(arm, frame)
        lower = max(Q(0), forecast - value * weight) if value is not None else Q(0)
        tape.update(f"{frame[0]}|{lower}\n".encode())
        observed_days[frame[1]].append((lower, lower - actual))
    day_reports = {}
    for day, observed in observed_days.items():
        lower, errors = zip(*observed, strict=True)
        positive = [value for value in errors if value > 0]
        day_reports[day] = {"links": len(errors), "misses": len(positive), "zero_floors": lower.count(0),
                            "sum_lower_W": sum(lower), "sum_shortfall_W": sum(positive, Q(0)),
                            "maximum_shortfall_W": max(positive, default=Q(0))}
    fields = list(day_reports.values())
    n = len(august)
    expected = {"days": len(fields), "links": n, "covered_days": sum(r["misses"] == 0 for r in fields),
                "covered_links": n - sum(r["misses"] for r in fields), "zero_floors": sum(r["zero_floors"] for r in fields),
                "mean_lower_W": sum(r["sum_lower_W"] for r in fields) / n,
                "mean_shortfall_W": sum(r["sum_shortfall_W"] for r in fields) / n,
                "maximum_shortfall_W": max(r["maximum_shortfall_W"] for r in fields),
                "lower_tape_sha256": tape.hexdigest(), "by_day": day_reports}
    require(encode(expected) == encode(reports), f"all August lower bounds and aggregates {arm}")
    return len(scores)


def main():
    plan = load(HERE / "protocol.json")
    bound = bind(plan)
    data = archive(plan, bound)
    frames = rebuild(plan, bound, data)
    july = [r for r in frames if r[1][:7] == plan["calibration_month"]]
    august = [r for r in frames if r[1][:7] == plan["evaluation_month"]]
    card_file = HERE / "results/calibration.json"
    card, study = load(card_file), load(HERE / "results/study.json")
    require(study["freeze_sha256"] == card["freeze_sha256"] == digest(HERE / "freeze.json")
            and study["calibration_sha256"] == digest(card_file), "frozen calibration linkage")
    require(card["links"] == len(july) and study["evaluation_links"] == len(august), "disjoint archive partitions")
    checked = sum(audit_arm(plan, arm, july, august, card["arms"][arm], study["arms"][arm]) for arm in plan["arms"])
    base, ramp = [study["arms"][a] for a in ("profile_day", "profile_ramp_day")]
    b_days = {d for d, r in base["by_day"].items() if r["misses"] == 0}
    r_days = {d for d, r in ramp["by_day"].items() if r["misses"] == 0}
    days = set(base["by_day"])
    delta = Q(ramp["mean_lower_W"]) - Q(base["mean_lower_W"])
    criterion = (Q(len(r_days), len(days)) >= Q(plan["coverage_target"]) and len(r_days) >= len(b_days) and delta > 0)
    require(study["primary"] == {"criterion_met": criterion, "ramp_minus_constant_covered_days": len(r_days) - len(b_days),
                                "ramp_minus_constant_mean_lower_W": str(delta), "paired_coverage": {
                                    "both": len(b_days & r_days), "constant_only": len(b_days - r_days),
                                    "ramp_only": len(r_days - b_days), "neither": len(days - (r_days | b_days))}},
            "paired-day coverage and primary decision")
    print(json.dumps({"status": "PASS", "reconstructed_links": len(frames), "verified_calibration_units": checked,
                      "verified_august_point_bounds": len(august) * len(plan["arms"])}))


if __name__ == "__main__":
    main()
