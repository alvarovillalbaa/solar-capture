"""Bind the matricial power comparison and recover matched five-minute links."""

from datetime import timedelta
from fractions import Fraction as Q
from hashlib import file_digest
import importlib.util
import json
from pathlib import Path
import sys
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
MATRIX = HERE.parent / "pv-lab-matrix-v1"


class Link(NamedTuple):
    edge: int
    left_label: str
    right_label: str
    left: Q
    right: Q
    forecasts: tuple


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    try:
        spec.loader.exec_module(result)
    finally:
        sys.path.pop(0)
    return result


def inputs(protocol):
    path = OWNER / "docs/results/2026/11-25/pv-lab-matrix-verification.json"
    require(digest(path) == protocol["parent_owner_receipt_sha256"], "accepted parent receipt")
    receipt = load(path)
    require(receipt["status"] == "PASS", "accepted electrical comparison")
    for name, sha in receipt["files_sha256"].items():
        require(digest(OWNER.parent / name) == sha, f"unchanged matrix source {name}")
    plan = load(MATRIX / "protocol.json")
    study, audit = [load(MATRIX / "results" / f"{part}.json") for part in ("study", "audit")]
    require(study["status"] == audit["status"] == "PASS"
            and study["counts"] == audit["counts"] == receipt["counts"]
            and study["counts"]["scored_links"] == protocol["expected_scored_links"]
            and study["evaluation_month"] == protocol["source_month"]
            and study["freeze_sha256"] == audit["freeze_sha256"] == receipt["freeze_sha256"]
            and protocol["arms"] == [*plan["models"], "persistence"], "same admitted cohort and electrical arms")
    earlier = module("registered_matrix", MATRIX / "run.py")
    return plan, study, earlier, earlier.bound_inputs(plan)


def read(protocol, bundle, independent=False):
    plan, study, parent, prior = bundle
    previous, _, declared, thermal, scale, original = prior
    duration = timedelta(seconds=protocol["seconds_per_link"])
    if independent:
        audit = module("independent_matrix_reader", MATRIX / "independent.py")
        rows = audit.reread_rows(previous, declared)
        ref, slope, knots = audit.reread_card(previous)
        data = audit.workbook(plan, previous["workbook_sheet"])
        irrad, temperatures = sorted({g for g, _ in data}), sorted({t for _, t in data})

        def values(g, t):
            missing, alternatives = audit.compensate(data, irrad, temperatures, g, t)
            require(not missing, "no missing positive-weight matrix corner")
            return audit.weighted(knots, g) * (1 + slope * (t - ref)), *alternatives
    else:
        rows = parent.raw(previous, declared)
        lab = parent.card(previous)
        grid = parent.read_grid(parent.BOOK, previous["workbook_sheet"],
                                plan["matrix_cells"], plan["published_blank_cells"])

        def values(g, t):
            missing, alternatives = parent.interpolate(grid, g, t)
            require(not missing, "no missing positive-weight matrix corner")
            return original.power_curve(lab, g, t), *alternatives

    thermal_predictions = thermal["predictions"]["right_memory"]["forecasts"]
    results = []
    for expected, forecast, ledger in zip(thermal["august_edges"], thermal_predictions,
                                          study["ledger"], strict=True):
        edge, status, reasons = ledger
        require(edge == expected == forecast[0], "same frozen thermal edge")
        if status != "scored":
            continue
        t0, g, _, p0 = rows[edge - 1]
        t1, _, _, p1 = rows[edge]
        require(not reasons and t1 - t0 == duration and min(p0, p1) >= 0, "true adjacent Pm points")
        estimated = Q(sum(forecast[1:]), 4 * scale)
        powers = (*values(g, estimated), p0)
        require(min(powers) >= 0, "nonnegative scheduled power forecast")
        results.append(Link(edge, t0.isoformat(), t1.isoformat(), p0, p1, powers))
    require(len(results) == protocol["expected_scored_links"], "all supported links recovered")
    key = protocol["electrical_query"]
    for i, name in enumerate(plan["models"]):
        expected = Q(study["pooled"]["scores"][key][name]["MAE_W"])
        require(sum(abs(row.forecasts[i] - row.right) for row in results) == len(results) * expected,
                f"same matrix power scores for {name}")
    return results


def runs(links):
    group = []
    for link in links:
        if group and link.edge != group[-1].edge + 1:
            yield group
            group = []
        if group:
            require(group[-1].right_label == link.left_label and group[-1].right == link.left,
                    "same common knot for contiguous links")
        group.append(link)
    if group:
        yield group
