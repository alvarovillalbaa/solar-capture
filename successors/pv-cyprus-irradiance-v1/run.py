"""Replay a frozen June-trained irradiance forecast on the Cyprus DC cohort."""

import argparse
from collections import defaultdict
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
from itertools import product
import json
from pathlib import Path
import sys

from irradiance import deviations, origins, prediction, profile, raw_trend

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
DC = HERE.with_name("pv-cyprus-dc-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/pv-cyprus-dc-verification.json"
FILES = ("README.md", "protocol.json", "irradiance.py", "run.py", "tests/test_irradiance.py")
TEMPERATURES = ("left_memory", "right_memory")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(",", ":")) + "\n").encode()


def parent_study(plan):
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "bound DC receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS", "verified DC study")
    for name, value in receipt["artifacts_sha256"].items():
        require(digest(OWNER / name) == value, f"unchanged DC artifact {name}")
    freeze = DC / "freeze.json"
    require(digest(freeze) == receipt["freeze_sha256"], "unchanged DC freeze")
    for name, value in load(freeze)["files_sha256"].items():
        require(digest(DC / name) == value, f"unchanged DC source {name}")
    spec = importlib.util.spec_from_file_location("cyprus_dc_study", DC / "run.py")
    dc = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(DC))
    try:
        spec.loader.exec_module(dc)
    finally:
        sys.path.pop(0)
    return dc, load(DC / "protocol.json"), load(DC / "results/study.json")


def average_absolute(errors):
    return sum(map(abs, errors)) / len(errors)


def choose(selection, plan, support):
    trials = []
    for a, b in product(map(Q, plan["level_weights"]), map(Q, plan["slope_weights"])):
        errors = [prediction(origin, features, a, b, support) - measured
                  for origin, features, measured in selection]
        trials.append({"level_weight": a, "slope_weight": b, "MAE_W_m2": average_absolute(errors)})
    best = min(trials, key=lambda row: (row["MAE_W_m2"], -row["level_weight"],
                                      abs(row["slope_weight"]), row["slope_weight"]))
    return trials, best


def scores(errors, by_month, by_day):
    def metrics(values):
        return {"mae": average_absolute(values), "max_error": max(map(abs, values)),
                "bias": sum(values) / len(values)}

    def values_at(values, indices):
        return [values[i] for i in indices]

    persistence = errors["origin"]
    summaries = {}
    for name, values in errors.items():
        difference = [average_absolute(values_at(values, group)) -
                      average_absolute(values_at(persistence, group)) for group in by_day.values()]
        summaries[name] = {
            "pooled": metrics(values),
            "months": {month: metrics(values_at(values, group)) for month, group in by_month.items()},
            "daily_vs_origin": {"better": sum(x < 0 for x in difference),
                                "worse": sum(x > 0 for x in difference), "tied": difference.count(0)},
        }
    return summaries


def calculate(plan, dc, dc_plan, dc_study, freeze):
    previous, thermal_plan = dc.bind(dc_plan)
    thermal, row_type = dc.open_thermal()
    fits = thermal.bind(thermal_plan)
    path, header = thermal.bind_body()
    rows, flags = thermal.source_rows(path, header, thermal_plan, row_type)
    seconds = thermal_plan["source_seconds"]
    support = thermal_plan["screens"]["Gpoa"]
    links, dispositions = thermal.day_links(rows, seconds)
    require(len(rows) == previous["literal_rows"] and flags == previous["row_flags"]
            and dispositions == previous["link_dispositions"], "exact archive disposition")
    power = dc.electrical(path, header, rows)
    available = dict(origins(rows, seconds, support))
    clock = profile(rows, plan["profile_start"], plan["selection_start"],
                    support, plan["minimum_bin_observations"])

    test_links = [(a, b) for a, b in links if a.label[:7] in dc_plan["test_months"]]
    cutoff = dc_plan["minimum_origin_Gpoa_W_m2"]
    indices = [i for i, (a, _) in enumerate(test_links) if a.G >= cutoff]
    selected = [test_links[i] for i in indices]
    require(len(selected) == dc_study["evaluation_links"], "exact DC evaluation role count")
    selection = []
    for a, b in links:
        if a.G >= cutoff and plan["selection_start"] <= a.label[:10] < plan["selection_end_exclusive"]:
            origin = available[a.source_row]
            selection.append((origin, deviations(origin, clock, seconds), b.G))
    trials, best = choose(selection, plan, support)

    _, forecasts = thermal.predictions(thermal_plan, fits, test_links)
    ticks = 4 * thermal_plan["tick_scale_per_K"]
    recomputed = thermal.score_all(test_links, forecasts, ticks)["recursive"]["jul_aug_daylight"]
    require(encoded(recomputed) == encoded(previous["scores"]["recursive"]["jul_aug_daylight"]),
            "exact thermal scores on the parent role")
    gamma_key = dc_plan["primary_temperature_coefficient_per_K"]
    gamma = Q(gamma_key)
    parent_power = dc_study["evaluated_cases"][gamma_key]
    scale = Q(parent_power["fitted_scale_W"])

    by_month, by_day = defaultdict(list), defaultdict(list)
    irradiance_errors, power_errors = defaultdict(list), {arm: defaultdict(list) for arm in TEMPERATURES}
    tape, unsupported = [], 0
    for j, (i, (a, b)) in enumerate(zip(indices, selected, strict=True)):
        origin = available[a.source_row]
        features = deviations(origin, clock, seconds)
        unsupported += (features is None)
        light = {
            "origin": origin.irradiance,
            "trend": raw_trend(origin, support),
            "profile_only": prediction(origin, features, 1, 0, support),
            "selected": prediction(origin, features, best["level_weight"], best["slope_weight"], support),
            "measured_end": b.G,
        }
        tape.append([a.source_row, b.source_row, light])
        by_month[b.label[:7]].append(j)
        by_day[b.label[:10]].append(j)
        for name, irradiance in light.items():
            irradiance_errors[name].append(irradiance - b.G)
            for arm in TEMPERATURES:
                temperature = Q(forecasts["recursive"][arm][i], ticks)
                power_errors[arm][name].append(scale * dc.response(irradiance, temperature, gamma)
                                                - power[b.source_row][0])

    irradiance_scores = scores(irradiance_errors, by_month, by_day)
    power_scores = {arm: scores(errors, by_month, by_day) for arm, errors in power_errors.items()}
    recovered = {}
    for arm, cases in power_scores.items():
        for name, control in (("origin", "origin_G"), ("measured_end", "measured_end_G")):
            expected = parent_power["modes"]["recursive"][control]["scores"][arm]
            require(dc.metrics(power_errors[arm][name]) == {key: Q(value) for key, value in expected.items()},
                    f"exact DC parent control {arm}/{name}")
        base, selected_mae, end = (cases[name]["pooled"]["mae"] for name in
                                   ("origin", "selected", "measured_end"))
        recovered[arm] = (base - selected_mae) / (base - end) if base > end else None

    primary = power_scores["right_memory"]
    met = (irradiance_scores["selected"]["pooled"]["mae"] < irradiance_scores["origin"]["pooled"]["mae"]
           and all(primary["selected"]["months"][m]["mae"] < primary["origin"]["months"][m]["mae"]
                   for m in by_month))
    return {
        "status": "PASS", "version": plan["version"], "freeze_sha256": freeze, "primary_criterion_met": met,
        "evaluation_links": len(selected), "selection_links": len(selection), "clock_profile": clock,
        "selection_scores": trials, "selected_parameters": best, "evaluation_fallbacks": unsupported,
        "selection_fallbacks": sum(features is None for _, features, _ in selection),
        "links_by_month": {name: len(group) for name, group in by_month.items()}, "days": len(by_day),
        "evaluation_tape_sha256": sha256(encoded(tape)).hexdigest(),
        "irradiance_W_m2": irradiance_scores, "dc_W": power_scores, "gap_recovered": recovered,
        "measured_origin_dc_persistence": dc_study["measured_origin_dc_persistence"],
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    args = cli.parse_args()
    plan = load(HERE / "protocol.json")
    parent = parent_study(plan)
    path = HERE / "freeze.json"
    payload = {"version": plan["version"], "before_first_fit_and_score": True,
               "files_sha256": {n: digest(HERE / n) for n in FILES}}
    if args.action == "freeze":
        with path.open("xb") as stream:
            stream.write(encoded(payload))
        print(digest(path))
        return
    pin = args.freeze_sha256
    require(digest(path) == pin and load(path) == payload, "external pin and frozen irradiance study")
    out = HERE / "results"
    capture = args.action == "capture"
    if capture:
        out.mkdir()

    def retain(name, value):
        target, body = out / name, encoded(value)
        if capture:
            with target.open("xb") as stream:
                stream.write(body)
        else:
            require(target.read_bytes() == body, f"exact replay {name}")

    retain("first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    result = calculate(plan, *parent, pin)
    retain("study.json", result)
    print(json.dumps({"status": result["status"], "criterion_met": result["primary_criterion_met"],
                      "study_sha256": digest(out / "study.json")}))


if __name__ == "__main__":
    main()
