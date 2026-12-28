"""Evaluate frozen Swiss thermal models on the University of Cyprus archive."""

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timedelta
from decimal import Decimal
from fractions import Fraction as Q
from hashlib import md5, sha256
import json
from pathlib import Path
import sys

from bridge import check_steps, compose, direct, faiman

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
AUGUST = HERE.with_name("pv-august-holdout-v1")
TRAINING = HERE.with_name("pv-memory-transfer-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/pv-august-holdout-verification.json"
FROZEN = ("README.md", "protocol.json", "acquisition.json", "run.py", "bridge.py", "tests/test_bridge.py")
FIT_ARMS = ("left_memory", "right_memory", "left_steady", "right_steady")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(",", ":")) + "\n").encode()


def bind(plan):
    require(digest(RECEIPT) == plan["august_owner_receipt_sha256"], "bound August result and audit")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS", "accepted parent evidence")
    for name, expected in receipt["files_sha256"].items():
        require(digest(OWNER.parent / name) == expected, f"accepted August artifact {name}")
    frozen = TRAINING / "freeze.json"
    require(digest(frozen) == plan["training_implementation_freeze_sha256"], "frozen ordered extension")
    for base, key in ((TRAINING, "files_sha256"), (OWNER, "source_files_sha256")):
        for name, expected in load(frozen)[key].items():
            require(digest(base / name) == expected, f"bound original fit method and inputs {name}")
    prior = load(AUGUST / "results/study.json")
    require(prior["status"] == "PASS" and prior["freeze_sha256"] == receipt["freeze_sha256"], "accepted fit cards")
    return prior


def bind_body():
    source = load(HERE / "acquisition.json")
    path = HERE / source["raw_path"]
    raw = path.read_bytes()
    require(len(raw) == source["raw_bytes"] and sha256(raw).hexdigest() == source["raw_sha256"]
            and md5(raw, usedforsecurity=False).hexdigest() == source["publisher_md5"], "same Zenodo CSV")
    return path, source["header"]


def numeric(token, decoder):
    token = token.strip()
    if token.lower() in ("", "na", "nan", "inf", "+inf", "-inf", "infinity", "-infinity"):
        return None
    return Q(decoder(token))


def date_from_parts(token):
    date, time = token.split()
    day, month, year = map(int, date.split("-"))
    return datetime(year, month, day, *map(int, time.split(":")))


def source_rows(path, expected_header, plan, row_type):
    result = []
    dispositions = Counter()
    with path.open(newline="", encoding="utf-8-sig") as original, path.open(newline="", encoding="utf-8-sig") as copy:
        main = csv.DictReader(original, strict=True)
        alternative = csv.reader(copy, strict=True)
        header = next(alternative)
        require(main.fieldnames == header == expected_header, "published channel header")
        fields = plan["fields"]
        indices = [header.index(k) for k in fields]
        position = header.index("time_stamp")
        stamp, previous = None, None
        for index, (row, alt) in enumerate(zip(main, alternative, strict=True)):
            stamp = datetime.strptime(row["time_stamp"], "%d-%m-%Y %H:%M:%S")
            values = tuple(numeric(row[k], Q) for k in fields)
            require(stamp == date_from_parts(alt[position])
                    and values == tuple(numeric(alt[i], Decimal) for i in indices),
                    "independent exact source parsing")
            require(previous is None or stamp > previous, "strict chronology")
            previous = stamp
            reasons = []
            for name, value in zip(fields, values, strict=True):
                low, high = plan["screens"][name]
                if value is None:
                    reasons.append(f"missing/{name}")
                elif not low <= value <= high:
                    reasons.append(f"range/{name}")
            dispositions.update(reasons or ("eligible",))
            result.append(row_type(index, stamp.isoformat(), *values, tuple(reasons)))
    require(result[0].label == plan["start_label"] and
            stamp + timedelta(seconds=plan["source_seconds"]) == datetime.fromisoformat(plan["end_label_exclusive"]),
            "whole fixed archive window")
    return result, dict(dispositions)


def day_links(rows, seconds):
    accepted, answers = [], Counter()
    for left, right in zip(rows, rows[1:]):
        span = datetime.fromisoformat(right.label) - datetime.fromisoformat(left.label)
        if span != timedelta(seconds=seconds):
            answers["cadence"] += 1
        elif left.label[:10] != right.label[:10]:
            answers["day_boundary"] += 1
        elif left.reasons or right.reasons:
            answers["rejected_endpoint"] += 1
        else:
            accepted.append((left, right))
            answers["scored"] += 1
    require(sum(answers.values()) == len(rows) - 1, "complete link accounting")
    return accepted, dict(answers)


def available_links(links, row_type):
    last = None
    for left, right in links:
        keep = left.backside if last != left.source_row else None
        yield left._replace(backside=keep), row_type(right.source_row, right.label, None, None, None, None, ())
        last = right.source_row


def measured_step(rho, inputs, drives, scale):
    return [round(scale * direct(left.backside, left.air, rho, (a + b) / 2))
            for (left, _), (a, b) in zip(inputs, drives, strict=True)]


def predictions(plan, prior, linked):
    sys.path.insert(0, str(TRAINING))
    try:
        import source
        import forecast
    finally:
        sys.path.pop(0)
    record, _, _ = source.parent_modules()
    training_protocol = load(TRAINING / "protocol.json")
    _, training = source.linked(training_protocol, independent=True)
    require([r.source_row for _, r in training] == prior["training_edges"], "same exact July training rows")
    step = plan["source_seconds"] // plan["fit_seconds"]
    require(step * plan["fit_seconds"] == plan["source_seconds"] and
            training_protocol["seconds_per_link"] == plan["fit_seconds"], "whole-step weather-hold bridge")
    scale = plan["tick_scale_per_K"]
    available = list(available_links(linked, record.Row))
    queries = [(left.G, -left.wind) for left, _ in available]
    states, local, cards = {}, {}, {}
    for name in FIT_ARMS:
        side, _ = name.split("_")
        fit = prior["predictions"][name]
        coeff, error = (Q(fit[k]) for k in ("coefficient", "training_error_K"))
        calibration = list(record.samples(training, side))
        cap, outside, d = forecast.extend(calibration, queries, coeff, error)
        require(cap == Q(fit["cap_scaled_rise_K"]), "exact original response cap")
        rho, factor = compose(coeff, step)
        change = [(lo * factor, hi * factor) for lo, hi in d]
        cards[name] = {"original_coefficient": coeff, "bridged_coefficient": rho,
                       "temperature_rise_increment_multiplier": factor,
                       "queries_without_training_successor": outside, "original_cap_scaled_rise_K": cap}
        states[name] = [sum(row[1:]) for row in forecast.predict(available, "left", rho, change, scale)]
        local[name] = measured_step(rho, linked, change, 4 * scale)
        check_steps(coeff, d, linked, step, states[name], local[name], 4 * scale)
        if name == "right_memory":
            states["right_memory_unscaled"] = [sum(row[1:]) for row in forecast.predict(
                available, "left", coeff, d, scale)]
            local["right_memory_unscaled"] = measured_step(coeff, linked, d, 4 * scale)
            check_steps(coeff, d, linked, 1, states["right_memory_unscaled"],
                        local["right_memory_unscaled"], 4 * scale)
    zeros = [(Q(0), Q(0))] * len(linked)
    states["persistence"] = [sum(row[1:]) for row in forecast.predict(available, "left", Q(1), zeros, scale)]
    local["persistence"] = [round(4 * scale * left.backside) for left, _ in linked]
    controls = [round(4 * scale * faiman(left.G, left.wind, left.air)) for left, _ in linked]
    states["faiman"] = local["faiman"] = controls
    return cards, {"recursive": states, "one_step": local}


def score_all(linked, values, ticks):
    truth = [round(ticks * right.backside) for _, right in linked]
    strata = defaultdict(list)
    for i, (left, _) in enumerate(linked):
        strata["all"].append(i)
        strata[left.label[:7]].append(i)
        if left.label[5:7] in ("07", "08") and left.G >= 200:
            strata["jul_aug_daylight"].append(i)
    require(strata["jul_aug_daylight"], "registered primary population")
    reports = {}
    for mode, policy in values.items():
        residual = {key: [v - goal for v, goal in zip(rows, truth, strict=True)] for key, rows in policy.items()}
        out = {}
        for key, subset in strata.items():
            scores = {}
            for name, observed in residual.items():
                error = [observed[i] for i in subset]
                scores[name] = {"MAE_K": Q(sum(map(abs, error)), len(error) * ticks),
                                "bias_K": Q(sum(error), len(error) * ticks),
                                "maximum_K": Q(max(map(abs, error)), ticks)}
            side = [abs(residual["right_memory"][i]) - abs(residual["left_memory"][i]) for i in subset]
            out[key] = {"links": len(subset), "scores": scores,
                        "paired_right_better": sum(d < 0 for d in side),
                        "paired_left_better": sum(d > 0 for d in side), "ties": side.count(0)}
        reports[mode] = out
    return reports


def study(plan, prior, path, header, pin):
    sys.path.insert(0, str(TRAINING))
    try:
        import source
    finally:
        sys.path.pop(0)
    record, _, _ = source.parent_modules()
    rows, flags = source_rows(path, header, plan, record.Row)
    linked, counts = day_links(rows, plan["source_seconds"])
    require(linked, "nonempty year sample")
    cards, values = predictions(plan, prior, linked)
    scores = score_all(linked, values, 4 * plan["tick_scale_per_K"])
    primary = scores["recursive"]["jul_aug_daylight"]["scores"]
    contrast = {k: primary["right_memory"][k] - primary["left_memory"][k] for k in ("MAE_K", "maximum_K")}
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin,
            "literal_rows": len(rows), "row_flags": flags, "link_dispositions": counts, "cards": cards,
            "independently_checked_model_forecasts": 10 * len(linked),
            "primary_right_minus_left_K": contrast,
            "transferred_primary_ranking": all(d < 0 for d in contrast.values()), "scores": scores}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    prior, (path, header) = bind(plan), bind_body()
    freeze = HERE / "freeze.json"
    manifest = {"version": plan["version"], "before_first_transfer_scoring": True,
                "files_sha256": {n: digest(HERE / n) for n in FROZEN}}
    if args.action == "freeze":
        with freeze.open("xb") as out:
            out.write(encoded(manifest))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == manifest, "externally pinned Cyprus transfer")
    directory = HERE / "results"
    capture = args.action == "capture"
    if capture:
        directory.mkdir()

    def retain(name, value):
        destination, body = directory / name, encoded(value)
        if capture:
            with destination.open("xb") as out:
                out.write(body)
        else:
            require(destination.read_bytes() == body, f"exact replay {name}")

    retain("first-attempt.json", {"freeze_sha256": pin, "exclusive": True})
    value = study(plan, prior, path, header, pin)
    retain("study.json", value)
    print(json.dumps({"status": "PASS", "scored_links": value["link_dispositions"]["scored"],
                      "study_sha256": digest(directory / "study.json")}))


if __name__ == "__main__":
    main()
