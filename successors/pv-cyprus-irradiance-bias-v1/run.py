"""Seal, capture and replay the Cyprus irradiance-bias sensitivity."""

import argparse
import csv
from datetime import datetime, timedelta
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
from typing import NamedTuple

from bias import (
    affine_light_boxes, assignment, best_coverage, common_range, graph_closure,
    interval_from_slacks, point_in, slack_constraints, temperature_boxes,
)


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
FREEZE = HERE / "freeze.json"
ATTEMPT = HERE / "results/first-attempt.json"
RESULT = HERE / "results/study.json"
METHOD = ("README.md", "protocol.json", "run.py", "bias.py", "audit.py", "tests/test_bias.py")


class Reading(NamedTuple):
    stamp: datetime
    g: Q
    t: Q
    powers: tuple


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def encode(record):
    return (json.dumps(record, default=str, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def claim(path, record):
    with path.open("xb") as output:
        output.write(encode(record))


def check_pins(pins):
    for name, pin in pins.items():
        need(digest(OWNER / name) == pin, f"input pin {name}")


def bind(plan):
    parent_path = plan["parent_receipt"]
    acquisition_path = plan["acquisition"]
    pins = {parent_path: plan["parent_receipt_sha256"], acquisition_path: plan["acquisition_sha256"]}
    check_pins(pins)
    parent = read(OWNER / parent_path)
    acquisition = read(OWNER / acquisition_path)
    need(parent["status"] == "PASS" and acquisition["licence"] == "CC BY 4.0" and
         acquisition["raw_sha256"] == parent["source"]["publisher_csv_sha256"], "source version and reuse rights")
    raw_path = str(Path(acquisition_path).parent / acquisition["raw_path"])
    scale_path = plan["scale_receipt"]
    pins.update(parent["files_sha256"])
    pins.update({raw_path: acquisition["raw_sha256"], scale_path: parent["source"]["predecessor_receipt_sha256"]})
    check_pins(pins)
    scale = read(OWNER / scale_path)
    need(scale["status"] == "PASS", "frozen discovery status")
    pins.update(scale["files_sha256"])
    check_pins(pins)
    freeze = Path(plan["parent_freeze"])
    pins.update({str(freeze.parent / name): pin for name, pin in read(OWNER / freeze)["files_sha256"].items()})
    check_pins(pins)
    need((OWNER / raw_path).stat().st_size == acquisition["raw_bytes"], "frozen publisher bytes")
    return pins, OWNER / raw_path, acquisition["header"]


def freeze_record(plan):
    pins, _, _ = bind(plan)
    return {"study": plan["study"], "before_first_magnitude_diagnostic": True,
            "files_sha256": {name: digest(HERE / name) for name in METHOD}, "owner_inputs_sha256": pins}


def verify(plan, freeze_pin):
    need(digest(FREEZE) == freeze_pin, "freeze pin")
    need(read(FREEZE) == freeze_record(plan), "frozen method and inputs")


def read_raw(raw, header):
    values = []
    with raw.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream, strict=True)
        need(rows.fieldnames == header, "pinned publisher columns")
        for row in rows:
            stamp = datetime.strptime(row["time_stamp"], "%d-%m-%Y %H:%M:%S")
            values.append(Reading(stamp, Q(row["Gpoa"]), Q(row["Tmod"]),
                                  (Q(row["Pdc"]), Q(row["Vdc"])*Q(row["Idc"]))))
    return values


def roster(plan, records):
    need(len(records) == plan["source_rows"], "whole archive denominator")
    discovery_rows = read(OWNER / plan["discovery_result"])["both_channels"]
    discovers = [tie["rows"][1] for tie in discovery_rows]
    need(len(set(discovers)) == len(discovers) == plan["discovery_episodes"] and
         all(records[i].stamp.isoformat() == row["ending_label"] and row["direction"] == "increase"
             for i, row in zip(discovers, discovery_rows, strict=True)), "unchanged August discovery cohort")
    control = [i for i, sample in enumerate(records) if sample.stamp.isoformat()[:7] == plan["calendar_control_month"]
               and sample.stamp.time().isoformat() == plan["clock_label"]]
    need(len(control) == plan["calendar_control_days"], "scheduled calendar controls")
    return {"discovery": discovers, "june_control": control}


def episode(plan, records, issue):
    periods = plan["offsets_from_issue_in_labels"]
    ids = [issue + j for j in periods]
    if min(ids) < 0 or max(ids) >= len(records):
        return "missing_context", []
    nodes = [records[i] for i in ids]
    end = records[issue].stamp
    if end.time().isoformat() != plan["clock_label"] or any(
            n.stamp != end + timedelta(seconds=plan["label_period_s"]*j) or n.stamp.date() != end.date()
            for n, j in zip(nodes, periods, strict=True)):
        return "noncontiguous_clock_episode", []
    if min(n.g for n in nodes) < Q(plan["registered_irradiance_halfwidth_W_m2"]) + Q(plan["minimum_adjusted_irradiance_W_m2"]):
        return "irradiance_support", []
    if min(p for n in nodes for p in n.powers) <= Q(plan["power_halfwidth_W"]):
        return "nonpositive_power_box", []
    return None, nodes


def solve(plan, pin):
    _, raw, header = bind(plan)
    values = read_raw(raw, header)
    cohorts = roster(plan, values)
    dp = Q(plan["power_halfwidth_W"])
    dg = Q(plan["registered_irradiance_halfwidth_W_m2"])
    dt = Q(plan["temperature_halfwidth_K"])
    floor = Q(plan["minimum_adjusted_irradiance_W_m2"])
    margin = Q(plan["maximum_scale_step_fraction"])
    firm_clock_index = plan["offsets_from_issue_in_labels"].index(0)
    old = {
        "fixed": {row["source_row"]: row["seconds"] for row in read(OWNER / plan["fixed_parent"])["by_discovery"]},
        "samplewise": {row["source_row"]: row["seconds"] for row in read(OWNER / plan["wide_parent"])["by_discovery"]},
    }
    evaluated, study_rows = [], []
    for role, indices in cohorts.items():
        for issue in indices:
            refusal, samples = episode(plan, values, issue)
            row = {"cohort": role, "issue_source_row": issue, "issue_label": values[issue].stamp.isoformat(),
                   "support_refusal": refusal, "arms": {}}
            study_rows.append(row)
            if refusal is not None:
                need(role != "discovery", "parent discovery lost support")
                continue
            powers = tuple(p for sample in samples for p in sample.powers)
            graph = graph_closure([sample.powers for sample in samples], dp, margin)
            lights = [sample.g for sample in samples]
            designs = {mode: affine_light_boxes(lights, mode, firm_clock_index, dg) for mode in plan["forms"]}
            boxes_by_gamma = {}
            for gamma, coefficients in plan["gamma_arms_per_K"].items():
                temp = temperature_boxes([sample.t for sample in samples], list(map(Q, coefficients)), dt)
                boxes_by_gamma[gamma] = temp
                arms = {}
                for mode, (boxes, domain) in designs.items():
                    if graph is None:
                        arms[mode] = {"interval": None, "tight_lower": None,
                                      "tight_upper": None, "constant_refusal": ["power_ratio_cycle"]}
                    else:
                        arms[mode] = interval_from_slacks(slack_constraints(boxes, temp, powers, graph, dp, floor, domain))
                free = arms["samplewise_halfwidth"]["interval"]
                if role == "discovery":
                    baseline = any(Q(a)<=0<=Q(b) for a, b in old[gamma][issue])
                    need(point_in(free, dg) == baseline, "exact old zero-lag compatibility")
                row["arms"][gamma] = arms
                if free is not None:
                    need(free[1] is None and free[0] is not None and free[0] >= 0, "monotone free-halfwidth feasibility")
                    arms["samplewise_halfwidth"]["minimum_assignment"] = assignment(
                        free[0], designs["samplewise_halfwidth"][0], temp, powers, graph, dp, floor)
            evaluated.append((row, powers, graph, designs, boxes_by_gamma))

    aggregates = {}
    for gamma in plan["gamma_arms_per_K"]:
        aggregate = {}
        for mode in plan["forms"]:
            items = [(row, row["arms"][gamma][mode]["interval"]) for row, *_ in evaluated]
            discovery = [(r, x) for r, x in items if r["cohort"] == "discovery"]
            june = [(r, x) for r, x in items if r["cohort"] == "june_control"]
            common = common_range([x for _, x in discovery])
            combined = common_range([x for _, x in items])
            selected, _ = best_coverage([x for _, x in discovery]) if mode != "samplewise_halfwidth" else (None, [])
            entry = {"all_discoveries": common, "all_discoveries_and_admitted_june_controls": combined,
                     "individually_compatible_discoveries": sum(x is not None for _, x in discovery),
                     "individually_compatible_june_controls": sum(x is not None for _, x in june)}
            baseline = dg if mode == "samplewise_halfwidth" else Q(0)
            entry["registered_baseline_discoveries"] = sum(point_in(x, baseline) for _, x in discovery)
            entry["registered_baseline_june_controls"] = sum(point_in(x, baseline) for _, x in june)
            if selected is not None:
                entry["best_common_parameter_from_discovery"] = selected
                for role, sub in (("discovery", discovery), ("june_control", june)):
                    entry[f"covered_{role}_rows"] = [r["issue_source_row"] for r, interval in sub if point_in(interval, selected)]
                witnesses = {}
                for row, powers, graph, designs, temps in evaluated:
                    if point_in(row["arms"][gamma][mode]["interval"], selected):
                        witnesses[str(row["issue_source_row"])] = assignment(
                            selected, designs[mode][0], temps[gamma], powers, graph, dp, floor)
                entry["selected_assignments"] = witnesses
            aggregate[mode] = entry
        aggregates[gamma] = aggregate
    return {"study": plan["study"], "freeze_sha256": pin, "source_rows": len(values),
            "episodes": study_rows, "aggregates": aggregates}


def attempt_record(plan, pin):
    return {"study": plan["study"], "freeze_sha256": pin, "state": "exclusive_first_capture"}


def replay_input(plan, freeze_pin, result_pin):
    verify(plan, freeze_pin)
    need(ATTEMPT.read_bytes() == encode(attempt_record(plan, freeze_pin)), "first attempt")
    need(digest(RESULT) == result_pin, "study pin")
    return read(RESULT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    if args.action == "seal":
        need(not ATTEMPT.exists() and not RESULT.exists(), "study version already claimed")
        claim(FREEZE, freeze_record(plan))
        print(digest(FREEZE))
    elif args.action == "capture":
        verify(plan, args.freeze_sha256)
        need(not RESULT.exists(), "study version already captured")
        ATTEMPT.parent.mkdir(exist_ok=True)
        claim(ATTEMPT, attempt_record(plan, args.freeze_sha256))
        claim(RESULT, solve(plan, args.freeze_sha256))
        print(digest(RESULT))
    else:
        replay_input(plan, args.freeze_sha256, args.study_sha256)
        need(RESULT.read_bytes() == encode(solve(plan, args.freeze_sha256)), "byte-identical replay")
        print(args.study_sha256)


if __name__ == "__main__":
    main()
