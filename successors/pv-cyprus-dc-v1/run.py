"""Assess point DC power with frozen thermal forecasts and matched irradiance."""

import argparse
import csv
from decimal import Decimal
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

from power import attribution, fit_scale, response

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
THERMAL = HERE.with_name("pv-cyprus-transfer-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/pv-cyprus-transfer-verification.json"
FROZEN = ("README.md", "protocol.json", "run.py", "power.py", "tests/test_power.py")
FIELDS = ("Pdc", "Vdc", "Idc")
MODELED = ("left_memory", "right_memory", "right_steady", "right_memory_unscaled", "faiman")


def need(ok, label):
    if not ok:
        raise ValueError(label)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(",", ":")) + "\n").encode()


def bind(plan):
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "accepted independent-site thermal receipt")
    receipt = load(RECEIPT)
    need(receipt["status"] == "PASS", "accepted parent study")
    for name, expected in receipt["artifacts_sha256"].items():
        need(digest(OWNER / name) == expected, f"unchanged thermal evidence {name}")
    frozen = THERMAL / "freeze.json"
    need(digest(frozen) == receipt["freeze_sha256"], "original thermal freeze")
    for name, expected in load(frozen)["files_sha256"].items():
        need(digest(THERMAL / name) == expected, f"unchanged thermal implementation {name}")
    return load(THERMAL / "results/study.json"), load(THERMAL / "protocol.json")


def open_thermal():
    spec = importlib.util.spec_from_file_location("cyprus_thermal_forecast", THERMAL / "run.py")
    old = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(THERMAL))
    try:
        spec.loader.exec_module(old)
    finally:
        sys.path.pop(0)
    sys.path.insert(0, str(old.TRAINING))
    try:
        import source
    finally:
        sys.path.pop(0)
    return old, source.parent_modules()[0].Row


def electrical(path, header, thermal_rows):
    result = []
    with path.open(newline="", encoding="utf-8-sig") as f, path.open(newline="", encoding="utf-8-sig") as g:
        first = csv.DictReader(f, strict=True)
        second = csv.reader(g, strict=True)
        need(first.fieldnames == next(second) == header, "same publisher header")
        fields = [header.index(k) for k in FIELDS]
        for i, (row, alt, thermal) in enumerate(zip(first, second, thermal_rows, strict=True)):
            parsed = tuple(Q(row[k]) for k in FIELDS)
            need(parsed == tuple(Q(Decimal(alt[j])) for j in fields)
                 and thermal.source_row == i and all(x >= 0 for x in parsed),
                 "matched power, voltage and current readings")
            result.append(parsed)
    return result


def metrics(errors):
    return {"MAE_W": sum(map(abs, errors)) / len(errors),
            "maximum_W": max(map(abs, errors)),
            "bias_W": sum(errors) / len(errors)}


def scores(predicted, target):
    return {name: metrics([y - z for y, z in zip(data, target, strict=True)])
            for name, data in predicted.items()}


def power_cases(gain, gamma, thermals, origins, endings, truth):
    output = {}
    for label, light in (("origin_G", origins), ("measured_end_G", endings)):
        errors = {}
        for name, t in thermals.items():
            errors[name] = [gain * response(g, temp, gamma) - measured
                            for g, temp, measured in zip(light, t, truth, strict=True)]
        difference = [abs(b) - abs(a) for a, b in zip(errors["left_memory"], errors["right_memory"], strict=True)]
        output[label] = {"scores": {name: metrics(values) for name, values in errors.items()},
                         "right_minus_left_MAE_W": sum(difference) / len(difference),
                         "right_better": sum(d < 0 for d in difference),
                         "left_better": sum(d > 0 for d in difference), "tied": difference.count(0)}
    return output


def calculate(plan, previous, parent, freeze):
    producer, row_type = open_thermal()
    training_fits = producer.bind(parent)
    path, header = producer.bind_body()
    rows, flags = producer.source_rows(path, header, parent, row_type)
    linked, counts = producer.day_links(rows, parent["source_seconds"])
    need(len(rows) == previous["literal_rows"] and flags == previous["row_flags"]
         and counts == previous["link_dispositions"], "same complete thermal admission")
    measured = electrical(path, header, rows)
    training = [(row.G, row.backside, measured[row.source_row][0]) for row in rows if
                row.label[:7] == plan["calibration_month"] and not row.reasons
                and row.G >= plan["minimum_origin_Gpoa_W_m2"]]
    test_links = [(a, b) for a, b in linked if a.label[:7] in plan["test_months"]]
    _, calculated = producer.predictions(parent, training_fits, test_links)
    ticks = 4 * parent["tick_scale_per_K"]
    current_scores = producer.score_all(test_links, calculated, ticks)
    for mode in calculated:
        saved = previous["scores"][mode]["jul_aug_daylight"]
        need(encoded(current_scores[mode]["jul_aug_daylight"]) == encoded(saved),
             "byte-aligned frozen thermal scores on electrical cohort")
    indices = [i for i, (l, _) in enumerate(test_links) if l.G >= plan["minimum_origin_Gpoa_W_m2"]]
    selected = [test_links[i] for i in indices]
    truth = [measured[b.source_row][0] for _, b in selected]
    initial_power = [measured[a.source_row][0] for a, _ in selected]
    origin = [a.G for a, _ in selected]
    ending = [b.G for _, b in selected]
    power_discrepancy = [measured[b.source_row][0] - measured[b.source_row][1] * measured[b.source_row][2]
                         for _, b in selected]
    maps = {}
    for name, tape in calculated.items():
        maps[name] = {arm: [Q(tape[arm][i], ticks) for i in indices] for arm in MODELED}
        maps[name].update(origin_temperature=[a.backside for a, _ in selected],
                          fixed_25C=[Q(25)] * len(indices),
                          measured_end_temperature=[b.backside for _, b in selected])
    reports = {}
    reference = plan["primary_temperature_coefficient_per_K"]
    for name in plan["relative_temperature_coefficients_per_K"]:
        gamma = Q(name)
        gain = fit_scale(training, gamma)
        modes = {k: power_cases(gain, gamma, v, origin, ending, truth) for k, v in maps.items()}
        reports[name] = {"fitted_scale_W": gain, "modes": modes}
        if name == reference:
            components = {}
            replay = maps["recursive"]
            for arm in ("left_memory", "right_memory"):
                parts = [attribution(gain, gamma, a, b, prediction, target, power) for a, b, prediction, target, power
                         in zip(origin, ending, replay[arm], replay["measured_end_temperature"], truth, strict=True)]
                components[arm] = {key: metrics(series) for key, series in zip(
                    ("irradiance_substitution", "temperature_substitution", "remaining_discrepancy"),
                    zip(*parts, strict=True), strict=True)}
            reports[name]["recursive_error_components"] = components
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": freeze,
            "literal_electrical_records": len(measured), "calibration_rows": len(training),
            "evaluation_links": len(selected), "evaluated_cases": reports,
            "measured_origin_dc_persistence": scores({"origin_Pdc": initial_power}, truth)["origin_Pdc"],
            "dc_vs_voltage_times_current": {**metrics(power_discrepancy),
                "within_5W_or_5_percent": sum(abs(e) <= max(Q(5), abs(y) / 20)
                                             for e, y in zip(power_discrepancy, truth, strict=True))}}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    args = cli.parse_args()
    plan = load(HERE / "protocol.json")
    previous, parent = bind(plan)
    path = HERE / "freeze.json"
    payload = {"version": plan["version"], "before_first_electrical_scoring": True,
               "files_sha256": {n: digest(HERE / n) for n in FROZEN}}
    if args.action == "freeze":
        with path.open("xb") as stream:
            stream.write(encoded(payload))
        print(digest(path))
        return
    pin = args.freeze_sha256
    need(digest(path) == pin and load(path) == payload, "external pin and frozen electrical study")
    out = HERE / "results"
    capture = args.action == "capture"
    if capture:
        out.mkdir()

    def retain(name, record):
        target, body = out / name, encoded(record)
        if capture:
            with target.open("xb") as stream:
                stream.write(body)
        else:
            need(target.read_bytes() == body, f"exact electrical replay {name}")

    retain("first-attempt.json", {"freeze_sha256": pin, "exclusive": True})
    value = calculate(plan, previous, parent, pin)
    retain("study.json", value)
    print(json.dumps({"status": value["status"], "evaluation_links": value["evaluation_links"],
                      "study_sha256": digest(out / "study.json")}))


if __name__ == "__main__":
    main()
