"""Capture or replay causal 15-minute DC lower forecasts."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from typing import NamedTuple

from floor import Link, fit, metrics


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-cyprus-irradiance-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/pv-cyprus-irradiance-verification.json"
FILES = ("README.md", "protocol.json", "floor.py", "run.py", "audit.py", "tests/test_floor.py")


class Archive(NamedTuple):
    path: Path
    rows: list
    selected: list
    temperatures: list
    power: list
    scale: Q
    gamma: Q
    support: list
    seconds: int
    dc: object


def require(ok, context):
    if not ok:
        raise ValueError(context)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encode(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(",", ":")) + "\n").encode()


def bind(plan):
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned irradiance receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS" and receipt["source_doi"] == plan["source_doi"], "accepted Cyprus evidence")
    for name, pin in receipt["artifacts_sha256"].items():
        require(digest(OWNER / name) == pin, f"unchanged irradiance artifact {name}")
    for name, pin in load(PARENT / "freeze.json")["files_sha256"].items():
        require(digest(PARENT / name) == pin, f"unchanged irradiance code {name}")
    spec = importlib.util.spec_from_file_location("bound_cyprus_irradiance", PARENT / "run.py")
    parent = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(PARENT))
    try:
        spec.loader.exec_module(parent)
    finally:
        sys.path.pop(0)
    return parent, load(PARENT / "protocol.json"), load(PARENT / "results/study.json")


def archive(plan, bound):
    parent, parent_plan, reference = bound
    dc, dc_plan, dc_study = parent.parent_study(parent_plan)
    prior, thermal_plan = dc.bind(dc_plan)
    thermal, row_type = dc.open_thermal()
    fits = thermal.bind(thermal_plan)
    path, header = thermal.bind_body()
    rows, flags = thermal.source_rows(path, header, thermal_plan, row_type)
    seconds = thermal_plan["source_seconds"]
    links, dispositions = thermal.day_links(rows, seconds)
    require(len(rows) == prior["literal_rows"] and flags == prior["row_flags"]
            and dispositions == prior["link_dispositions"], "frozen source admission")
    months = [plan["calibration_month"], plan["evaluation_month"]]
    require(months == dc_plan["test_months"] and seconds == 900, "chronological parent test partition")
    test = [(a, b) for a, b in links if a.label[:7] in months]
    indices = [i for i, (a, _) in enumerate(test) if a.G >= dc_plan["minimum_origin_Gpoa_W_m2"]]
    require(len(indices) == reference["evaluation_links"] == dc_study["evaluation_links"], "unchanged evaluation role count")
    _, predicted = thermal.predictions(thermal_plan, fits, test)
    ticks = 4 * thermal_plan["tick_scale_per_K"]
    outcomes = thermal.score_all(test, predicted, ticks)["recursive"]["jul_aug_daylight"]
    require(encode(outcomes) == encode(prior["scores"]["recursive"]["jul_aug_daylight"]), "unchanged recursive thermal forecasts")
    temperature = [Q(predicted["recursive"]["right_memory"][i], ticks) for i in indices]
    gamma = dc_plan["primary_temperature_coefficient_per_K"]
    return Archive(path, rows, [test[i] for i in indices], temperature, dc.electrical(path, header, rows),
                   Q(dc_study["evaluated_cases"][gamma]["fitted_scale_W"]), Q(gamma),
                   thermal_plan["screens"]["Gpoa"], seconds, dc)


def points(plan, bound, data):
    parent, parent_plan, earlier = bound
    available = dict(parent.origins(data.rows, data.seconds, data.support))
    clock = parent.profile(data.rows, parent_plan["profile_start"], parent_plan["selection_start"],
                           data.support, parent_plan["minimum_bin_observations"])
    require(encode(clock) == encode(earlier["clock_profile"]), "same frozen June profile")
    a, b = (Q(earlier["selected_parameters"][k]) for k in ("level_weight", "slope_weight"))
    irradiance_tape, result, errors = [], [], []
    for (left, right), temp in zip(data.selected, data.temperatures, strict=True):
        origin = available[left.source_row]
        features = parent.deviations(origin, clock, data.seconds)
        light = {"origin": origin.irradiance, "trend": parent.raw_trend(origin, data.support),
                 "profile_only": parent.prediction(origin, features, 1, 0, data.support),
                 "selected": parent.prediction(origin, features, a, b, data.support), "measured_end": right.G}
        irradiance_tape.append([left.source_row, right.source_row, light])
        pred = data.scale * data.dc.response(light["selected"], temp, data.gamma)
        scale = Q(1) if origin.previous is None else 1 + abs(origin.irradiance - origin.previous) / plan["ramp_scale_W_m2"]
        observed = data.power[right.source_row][0]
        result.append(Link(right.source_row, right.label[:10], pred, data.power[left.source_row][0], scale, observed))
        errors.append(pred - observed)
    require(sha256(encode(irradiance_tape)).hexdigest() == earlier["evaluation_tape_sha256"], "exact parent irradiance tape")
    point = earlier["dc_W"]["right_memory"]["selected"]["pooled"]
    require(data.dc.metrics(errors) == {k: Q(point[v]) for k, v in (("MAE_W", "mae"), ("bias_W", "bias"),
                                                                 ("maximum_W", "max_error"))}, "exact parent point DC scores")
    return result


def calibration(plan, links, pin):
    selected = [link for link in links if link.day[:7] == plan["calibration_month"]]
    require(selected, "observed July calibration links")
    return {"freeze_sha256": pin, "month": plan["calibration_month"], "links": len(selected),
            "arms": {arm: fit(selected, arm, Q(plan["coverage_target"])) for arm in plan["arms"]}}


def evaluate(plan, links, card, card_pin, pin):
    test = [link for link in links if link.day[:7] == plan["evaluation_month"]]
    require(test and len(test) + card["links"] == len(links), "complete disjoint August evaluation links")
    scores = {arm: metrics(test, arm, data["quantile_W"]) for arm, data in card["arms"].items()}
    constant, scaled = (scores[arm] for arm in ("profile_day", "profile_ramp_day"))
    pairs = {day: (left["misses"] == 0, scaled["by_day"][day]["misses"] == 0)
             for day, left in constant["by_day"].items()}
    covered_delta = scaled["covered_days"] - constant["covered_days"]
    floor_delta = scaled["mean_lower_W"] - constant["mean_lower_W"]
    decision = (Q(scaled["covered_days"], scaled["days"]) >= Q(plan["coverage_target"])
                and covered_delta >= 0 and floor_delta > 0)
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin, "calibration_sha256": card_pin,
            "evaluation_links": len(test), "evaluation_month": plan["evaluation_month"], "arms": scores,
            "primary": {"criterion_met": decision, "ramp_minus_constant_covered_days": covered_delta,
                        "ramp_minus_constant_mean_lower_W": floor_delta,
                        "paired_coverage": {"both": sum(a and b for a, b in pairs.values()),
                                            "constant_only": sum(a and not b for a, b in pairs.values()),
                                            "ramp_only": sum(b and not a for a, b in pairs.values()),
                                            "neither": sum(not a and not b for a, b in pairs.values())}}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    bound = bind(plan)
    freeze = HERE / "freeze.json"
    payload = {"version": plan["version"], "before_first_floor_calibration": True,
               "files_sha256": {name: digest(HERE / name) for name in FILES}}
    if args.action == "freeze":
        with freeze.open("xb") as output:
            output.write(encode(payload))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == payload, "external freeze pin and unchanged floor method")
    output = HERE / "results"
    if args.action == "capture":
        output.mkdir()

    def retain(name, value):
        path, body = output / name, encode(value)
        if args.action == "capture":
            with path.open("xb") as stream:
                stream.write(body)
        else:
            require(path.read_bytes() == body, f"byte-identical replay {name}")
        return digest(path)

    retain("first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    links = points(plan, bound, archive(plan, bound))
    card = calibration(plan, links, pin)
    card_pin = retain("calibration.json", card)
    result = evaluate(plan, links, card, card_pin, pin)
    print(json.dumps({"status": "PASS", "study_sha256": retain("study.json", result),
                      "evaluation_links": result["evaluation_links"], "primary": result["primary"]}, default=str))


if __name__ == "__main__":
    main()
