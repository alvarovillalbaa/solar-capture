"""Check the recorded selection and all signed errors from the publisher rows."""

import argparse
from collections import defaultdict
import csv
from datetime import datetime, timedelta
from decimal import Decimal
from fractions import Fraction as Q
from hashlib import sha256
import json

from run_residual import HERE, VIEWS, bind, digest, encode, frozen, matched, read, require


def number(token):
    token = token.strip()
    if token.lower() in ("", "na", "nan", "inf", "+inf", "-inf", "infinity", "-infinity"):
        return None
    return Q(Decimal(token))


def observations(source):
    limits = source.thermal_plan["screens"]["Gpoa"]
    forecast = source.irradiance_plan
    bins, light = defaultdict(list), {}
    raw = []
    with source.path.open(newline="", encoding="utf-8-sig") as body:
        for row in csv.DictReader(body, strict=True):
            stamp = datetime.strptime(row["time_stamp"], "%d-%m-%Y %H:%M:%S")
            g, t, y = (number(row[name]) for name in ("Gpoa", "Tmod", "Pdc"))
            raw.append((stamp, g, t, y))
            if g is not None and limits[0] <= g <= limits[1]:
                light[stamp] = g
                if forecast["profile_start"] <= stamp.date().isoformat() < forecast["selection_start"]:
                    bins[stamp.time()].append(g)
    profile = {}
    for clock, values in bins.items():
        if len(values) >= forecast["minimum_bin_observations"]:
            ordered = sorted(values)
            profile[clock] = ((ordered[len(values)//2] + ordered[(len(values)-1)//2])/2, len(values))
    require(encode({clock.isoformat(): data for clock, data in profile.items()}) ==
            encode(source.irradiance_archive["clock_profile"]), "independent June clock profile")
    return raw, light, profile


def rebuild(plan, source, raw, light, profile, calibration):
    lag = timedelta(seconds=900)
    parameters = source.irradiance_archive["selected_parameters"]
    level, slope = Q(parameters["level_weight"]), Q(parameters["slope_weight"])
    lo, hi = source.thermal_plan["screens"]["Gpoa"]

    def power(g, t):
        response = g/1000 if g > 125 else g*g/125000
        return response * (1 + source.gamma*(t-25)) * source.scale

    for left, right, temperature, _ in matched(plan, source, calibration):
        origin, g, t, measured = raw[left.source_row]
        ending, end_g, end_t, target = raw[right.source_row]
        require(ending-origin == lag and origin.date() == ending.date() and
                (origin.isoformat(), ending.isoformat(), g, end_g, t, end_t) ==
                (left.label, right.label, left.G, right.G, left.backside, right.backside),
                "same publisher rows and endpoints")
        prior = origin-lag
        predicted_g = g
        if prior.date() == origin.date() and prior in light and all(
                stamp.time() in profile for stamp in (prior, origin, ending)):
            anomaly = g - profile[origin.time()][0]
            trend = anomaly - light[prior] + profile[prior.time()][0]
            predicted_g = sorted((lo, profile[ending.time()][0] + level*anomaly + slope*trend, hi))[1]
        views = dict(zip(VIEWS, (power(predicted_g, temperature), power(g, temperature),
                                power(end_g, temperature), power(end_g, end_t)), strict=True))
        yield ending.isoformat(), power(g, t), measured, views, target


def nearest(value, unit):
    value = max(0, value)*unit
    whole, remainder = divmod(value.numerator, value.denominator)
    return whole + int(2*remainder > value.denominator or
                       (2*remainder == value.denominator and whole % 2 == 1))


def transport(family, weight, center, start, measured):
    if family == "additive":
        return center - weight*start + weight*measured
    return (1-weight)*center + weight*(center/start)*measured


def check_card(plan, data, card, pin):
    unit = plan["score_ticks_per_W"]
    cards = []
    for family in plan["families"]:
        for weight in map(Q, plan["weights"]):
            total = sum(abs(nearest(transport(family, weight, views["profile"], start, measured), unit)
                            - nearest(target, unit)) for _, start, measured, views, target in data)
            cards.append({"family": family, "weight": weight, "absolute_error_total_mW": total})
    ranked = sorted(cards, key=lambda candidate: (candidate["absolute_error_total_mW"], candidate["weight"]))
    winner = ranked[0]
    require(encode({"freeze_sha256": pin, "links": len(data), "trials": cards, "selected": winner}) ==
            encode(card), "independent June trial scores and selected correction")
    return winner


def score(data, view, winner, unit):
    names = ("absolute", "selected", "full_additive", "full_relative", "persistence")
    totals = {name: [] for name in names}
    clamps = dict.fromkeys(names, 0)
    daily = defaultdict(lambda: dict.fromkeys(names, 0))
    tape = []
    for label, start, measured, centers, target in data:
        center = centers[view]
        estimates = (center, transport(winner["family"], winner["weight"], center, start, measured),
                     center-start+measured, center*measured/start, measured)
        end = nearest(target, unit)
        values = {}
        for name, estimate in zip(names, estimates, strict=True):
            clamps[name] += estimate < 0
            error = nearest(estimate, unit)-end
            totals[name].append(error)
            daily[label[:10]][name] += abs(error)
            values[name] = error
        tape.append([label, values])
    n = len(data)
    arms = {name: {"links": n, "mae_W": Q(sum(map(abs, errors)), n*unit),
                   "bias_W": Q(sum(errors), n*unit), "maximum_absolute_W": Q(max(map(abs, errors)), unit)}
            for name, errors in totals.items()}
    signs = {}
    for control in ("absolute", "persistence"):
        differences = [day["selected"]-day[control] for day in daily.values()]
        signs[control] = {"better": sum(diff < 0 for diff in differences),
                          "equal": differences.count(0), "worse": sum(diff > 0 for diff in differences)}
    return {"arms": arms, "negative_powers_clamped": clamps, "daily_selected_vs": signs,
            "error_tape_sha256": sha256(encode(tape)).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    pin = parser.parse_args().freeze_sha256
    plan = read(HERE/"protocol.json")
    frozen(plan, pin)
    result_dir = HERE/"results"
    require(read(result_dir/"first-attempt.json") == {"freeze_sha256": pin, "exclusive": True},
            "exact first-attempt marker")
    card = result_dir/"calibration.json"
    source = bind(plan)
    raw = observations(source)
    june = list(rebuild(plan, source, *raw, True))
    winner = check_card(plan, june, read(card), pin)
    test = list(rebuild(plan, source, *raw, False))
    require({x[0][:10] for x in june}.isdisjoint(x[0][:10] for x in test), "disjoint dates")
    groups = {"pooled": test} | {month: [row for row in test if row[0].startswith(month)]
                                for month in plan["test_months"]}
    scores = {group: {view: score(data, view, winner, plan["score_ticks_per_W"]) for view in VIEWS}
              for group, data in groups.items()}
    differences = {}
    for month in plan["test_months"]:
        arms = scores[month]["profile"]["arms"]
        differences[month] = {name: arms["selected"]["mae_W"]-arms[name]["mae_W"]
                              for name in ("absolute", "persistence")}
    primary = {"monthly_selected_minus_controls_W": differences,
               "criterion_met": all(delta < 0 for by_control in differences.values() for delta in by_control.values())}
    record = {"version": plan["version"], "freeze_sha256": pin, "calibration_sha256": digest(card),
              "selected": winner, "scores": scores, "primary": primary}
    require(encode(record) == encode(read(result_dir/"study.json")), "independent signed tapes and primary decision")
    print(json.dumps({"status": "PASS", "calibration_links": len(june), "evaluation_links": len(test),
                      "unique_point_errors": len(test)*len(VIEWS)*len(scores["pooled"]["profile"]["arms"])}))


if __name__ == "__main__":
    main()
