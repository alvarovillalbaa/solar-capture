"""Compare sparse laboratory power maps on two measured months."""

import argparse
from collections import Counter
import csv
from datetime import datetime
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
WORKSPACE = OWNER.parent
LAB = HERE.with_name("pv-lab-matrix-v1")
POWER = HERE.with_name("pv-power-attribution-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/pv-lab-matrix-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
sys.path[:0] = [str(LAB), str(POWER)]
from matrix import read_grid, require, weights
from source import BOOK, card, digest, encoded, load, number
from triangle import gain_fit, metrics, point_maps


def bind():
    plan = load(HERE / "protocol.json")
    receipt = load(RECEIPT)
    require(digest(RECEIPT) == plan["parent_receipt_sha256"] and receipt["status"] == "PASS",
            "pinned prior laboratory verification")
    inputs = {WORKSPACE / name: pin for name, pin in receipt["files_sha256"].items()
              if Path(name).parent == LAB.relative_to(WORKSPACE)}
    for path in (LAB / "protocol.json", LAB / "matrix.py"):
        require(path in inputs, "prior receipt binds code and laboratory extraction")
    inputs.update({OWNER / name: pin for name, pin in plan["input_sha256"].items()})
    inputs[RECEIPT] = plan["parent_receipt_sha256"]
    require(all(digest(path) == pin for path, pin in inputs.items()), "unchanged source payload")
    prior = load(LAB / "protocol.json")
    power = load(POWER / "protocol.json")
    method = {
        "study": plan["study"],
        "files_sha256": {name: digest(HERE / name) for name in (
            "README.md", "protocol.json", "run_tri.py", "triangle.py", "independent_tri.py",
        )},
        "bound_owner_files_sha256": {str(path.relative_to(OWNER)): pin for path, pin in inputs.items()},
    }
    return plan, prior, power, method


def screen(points, grid, reference):
    results = []
    tref, gamma, knots = reference
    power25 = dict(knots)
    for address, stamp, g, t, y in points:
        cohort = input_role(grid, g, t, y)
        p = None
        if cohort is None:
            cohort, alternatives = point_maps(grid, g, t)
            if alternatives is not None:
                w25 = sum(power25[x] * w for x, w in weights(grid.irradiance, g))
                p = (w25 * (1 + gamma * (t - tref)), *alternatives)
                require(all(x > 0 for x in p), "positive source-map power")
        results.append((address, stamp, cohort, y, p))
    return results


def input_role(grid, g, t, y):
    if None in (g, t, y):
        return "missing_reading"
    if y < 0:
        return "negative_power"
    if not grid.irradiance[0] <= g <= grid.irradiance[-1]:
        return "outside_irradiance"
    if not grid.temperatures[0] <= t <= grid.temperatures[-1]:
        return "outside_temperature"
    return None


def records(path, month):
    previous = None
    with path.open(newline="", encoding="ascii") as file:
        data = csv.DictReader(file, delimiter=";", strict=True)
        data.fieldnames = [name.strip() for name in data.fieldnames]
        require(len(data.fieldnames) == len(set(data.fieldnames)) and
                {"Date", "Time", "Gpoa", "Tbom", "Pm"} <= set(data.fieldnames), "source field semantics")
        for address, row in enumerate(data, 2):
            stamp = datetime.strptime(row["Date"] + " " + row["Time"], "%d.%m.%Y %H:%M:%S")
            require(stamp.strftime("%Y-%m") == month and (previous is None or stamp > previous),
                    "strict within-month source clock")
            previous = stamp
            yield address, stamp, *(number(row[k]) for k in ("Gpoa", "Tbom", "Pm"))


def describe(plan, groups, gains):
    result = {}
    for name in ("rectangular", "triangle_added"):
        included = [(stamp.day, y, w) for _, stamp, role, y, w in groups if role == name]
        result[name] = {"points": len(included)}
        if not included:
            continue
        for view, factors in (("raw", [Q(1)] * len(gains)), ("july_gain", gains)):
            errors_by_model = [[(day, factors[i] * w[i] - y) for day, y, w in included] for i in range(len(factors))]
            reference = [e for _, e in errors_by_model[0]]
            result[name][view] = {}
            for model, deviations in zip(plan["models"], errors_by_model, strict=True):
                by_day = Counter()
                for (day, error), base in zip(deviations, reference, strict=True):
                    by_day[day] += abs(error) - abs(base)
                result[name][view][model] = metrics([e for _, e in deviations], reference) | {
                    "better_days": sum(v < 0 for v in by_day.values()),
                    "worse_days": sum(v > 0 for v in by_day.values()),
                    "tied_days": sum(v == 0 for v in by_day.values()),
                }
    return result


def compute(plan, prior, power, marker):
    grid = read_grid(BOOK, power["workbook_sheet"], prior["matrix_cells"], prior["published_blank_cells"])
    reference = card(power)
    groups = {month: screen(records(OWNER / filename, month), grid, reference)
              for month, filename in plan["months"].items()}
    calibration = [(y, p) for _, _, role, y, p in groups[plan["fit_month"]] if role == "rectangular"]
    gains = [gain_fit((y, w[i]) for y, w in calibration) for i in range(len(plan["models"]))]
    return marker | {
        "runs": {
            month: {
                "counts": dict(Counter(r[2] for r in group)),
                "ledger": [[address, role] for address, _, role, _, _ in group],
                "comparison": describe(plan, group, gains),
            } for month, group in groups.items()
        },
        "gain_calibration_rows": len(calibration),
        "gains": dict(zip(plan["models"], gains, strict=True)),
    }


def save(path, out):
    with path.open("xb") as file:
        file.write(encoded(out))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, prior, power, method = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh sparse-matrix study")
        save(FREEZE, method)
        print(digest(FREEZE))
        return
    require(digest(FREEZE) == args.freeze_sha256 and load(FREEZE) == method, "pinned sparse-matrix freeze")
    marker = {"study": plan["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        save(first, marker)
    else:
        require(load(first) == marker and digest(result) == args.study_sha256, "pinned first sparse-matrix outcome")
    if args.action == "audit":
        from independent_tri import audit
        report = audit(plan, prior, OWNER, BOOK, power, marker, load(result))
        sys.stdout.buffer.write(encoded(report | {"study_sha256": args.study_sha256}))
        return
    computed = compute(plan, prior, power, marker)
    if args.action == "capture":
        save(result, computed)
    else:
        require(result.read_bytes() == encoded(computed), "byte-identical sparse matrix replay")
    print(digest(result))


if __name__ == "__main__":
    main()
