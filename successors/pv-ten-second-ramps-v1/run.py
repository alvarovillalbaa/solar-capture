"""Audit coarsening of measured ten-second aggregate PV output."""

import argparse
from collections import defaultdict
import csv
from datetime import date, datetime, timedelta
from fractions import Fraction
import gzip
from hashlib import sha256
import json
from pathlib import Path
from typing import NamedTuple

from intake import FIELDS, require


HERE = Path(__file__).resolve().parent
FROZEN = ("README.md", "protocol.json", "source-manifest.json", "intake.py", "run.py", "power.csv.gz")


class Window(NamedTuple):
    second: int
    bins: tuple
    fine_delta_mW: int
    energy_error_mW_bins: int
    charge_mW_x60: int
    discharge_mW_x60: int
    active: bool


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def read_projection(plan):
    days = defaultdict(dict)
    counts = defaultdict(int)
    previous = None
    with gzip.open(HERE / "power.csv.gz", "rt", encoding="ascii", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        require(tuple(next(rows)) == FIELDS, "projected time and signed power columns")
        for label, field in rows:
            stamp = datetime.fromisoformat(label)
            require(stamp.tzinfo is None and stamp.microsecond == 0
                    and stamp.second % plan["native_seconds"] == 0
                    and (previous is None or stamp > previous), "strict local source labels and ten-second grid")
            previous = stamp
            second = stamp.hour * 3600 + stamp.minute * 60 + stamp.second
            counts["projected_bins"] += 1
            if label[:7] not in plan["source_months"]:
                counts["out_of_cohort_bins"] += 1
                continue
            if not field:
                counts["missing_phase_bins"] += 1
                continue
            signed = int(field)
            counts["negative_signed_bins"] += signed < 0
            days[stamp.date()][second] = max(0, signed)
    return days, dict(counts)


def describe_window(second, bins, active_mW):
    first, last = bins[0], bins[-1]
    fine_delta = max(abs(b - a) for a, b in zip(bins, bins[1:]))
    error = 15 * (first + last) - sum(bins[:-1])
    deviations = [
        60 * power - ((59 - 2 * i) * first + (2 * i + 1) * last)
        for i, power in enumerate(bins[:-1])
    ]
    return Window(second, bins, fine_delta, error, max(0, *deviations),
                  max(0, *(-d for d in deviations)), max(bins[:-1]) >= active_mW)


def groups(plan, daily):
    periods = []
    for month in plan["source_months"]:
        day = date.fromisoformat(month + "-01")
        while day.isoformat().startswith(month):
            complete = []
            candidates = range(0, 86400 - plan["coarse_seconds"], plan["coarse_seconds"])
            observed = daily[day]
            for second in candidates:
                bins = tuple(observed.get(t) for t in range(second, second + plan["coarse_seconds"] + 1,
                                                             plan["native_seconds"]))
                if None not in bins:
                    complete.append(describe_window(second, bins, plan["active_window_W"] * 1000))
            ramp_floor_mW_300s = plan["coarse_ramp_floor_W_per_minute"] * 5000
            endpoint_deltas = (abs(w.bins[-1] - w.bins[0]) for w in complete)
            coarse_delta = max(ramp_floor_mW_300s, max(endpoint_deltas, default=0))
            periods.append((day.isoformat(), len(candidates) - len(complete), coarse_delta, complete))
            day += timedelta(days=1)
    return periods


def check_ramp(window, coarse_delta, multiplier):
    n, d = multiplier.numerator, multiplier.denominator
    budget = coarse_delta * n
    scale = 30 * d
    a, b = window.bins[0], window.bins[-1]
    lower, upper = a * scale, b * scale
    cone = any(
        power * scale < max(0, lower - i * budget, upper - (30 - i) * budget)
        or power * scale > min(lower + i * budget, upper + (30 - i) * budget)
        for i, power in enumerate(window.bins)
    )
    secant = window.fine_delta_mW * scale > budget
    direct_cone = any(
        scale * abs(power - endpoint) > distance * budget
        for i, power in enumerate(window.bins)
        for endpoint, distance in ((a, i), (b, 30 - i))
    )
    require(cone == direct_cone and (not cone or secant), "independent endpoint-inequality check")
    return secant, cone


def tally(rows, gate):
    out = {
        "windows": len(rows), "ramp_and_envelope_exceedances": {
            model: [sum(row["violations"][model][i] for row in rows) for i in (0, 1)]
            for model in ("baseline", "twice", "june_fitted")
        },
        "power_gate_exceedances": sum(max(row["peak_charge_mW_x60"], row["peak_discharge_mW_x60"]) > gate
                                      for row in rows),
        "sum_signed_energy_error_mW_bins": sum(x["energy_error_mW_bins"] for x in rows),
        "sum_absolute_energy_error_mW_bins": sum(abs(x["energy_error_mW_bins"]) for x in rows),
    }
    if rows:
        for key in ("peak_charge_mW_x60", "peak_discharge_mW_x60"):
            h = max(rows, key=lambda row: row[key])
            out["maximum_" + key] = {"value": h[key], "day": h["day"], "second": h["second"]}
        h = max(rows, key=lambda row: abs(row["energy_error_mW_bins"]))
        out["largest_absolute_energy_error"] = {
            "signed_value_mW_bins": h["energy_error_mW_bins"], "day": h["day"], "second": h["second"],
        }
    return out


def calculate(plan, pin):
    require((plan["native_seconds"], plan["coarse_seconds"]) == (10, 300), "fixed thirty-bin measure")
    daily, counts = read_projection(plan)
    days = groups(plan, daily)
    ratios = [
        (Fraction(30 * w.fine_delta_mW, coarse), day, w.second)
        for day, _, coarse, windows in days if day.startswith(plan["calibration_month"]) for w in windows
    ]
    required, at, when = max(ratios)
    fitted = max(Fraction(1), required)
    models = {"baseline": Fraction(1), "twice": Fraction(2), "june_fitted": fitted}
    rows = []
    day_table = []
    gate = plan["diagnostic_power_limit_W"] * 60 * 1000
    for day, missing, coarse, windows in days:
        scored = [{
            "day": day, "second": w.second, "active": w.active, "fine_max_delta_mW_per_10s": w.fine_delta_mW,
            "energy_error_mW_bins": w.energy_error_mW_bins,
            "peak_charge_mW_x60": w.charge_mW_x60, "peak_discharge_mW_x60": w.discharge_mW_x60,
            "violations": {name: check_ramp(w, coarse, val) for name, val in models.items()},
        } for w in windows]
        day_table.append({"day": day, "coarse_delta_floor_and_max_mW_per_300s": coarse, "missing_windows": missing,
                          **tally(scored, gate)})
        rows.extend(scored)
    summaries = {}
    partitions = {month: [month] for month in plan["source_months"]}
    partitions["held_out"] = plan["held_out_months"]
    for key, months in partitions.items():
        selected = [row for row in rows if row["day"][:7] in months]
        found = [row for row in day_table if row["day"][:7] in months]
        summaries[key] = {
            "all": tally(selected, gate), "active": tally([row for row in selected if row["active"]], gate),
            "missing_windows": sum(row["missing_windows"] for row in found),
            "days_with_fitted_secant_exceedances": sum(
                row["ramp_and_envelope_exceedances"]["june_fitted"][0] > 0 for row in found
            ),
        }
    require(not summaries[plan["calibration_month"]]["all"]["ramp_and_envelope_exceedances"]["june_fitted"][0],
            "calibration factor covers every donor window")
    return {
        "version": plan["version"], "freeze_sha256": pin, "dataset_doi": plan["dataset_doi"],
        "counts": {**counts, "days": len(days), "complete_windows": len(rows),
                   "missing_windows": sum(r["missing_windows"] for r in day_table)},
        "units": {"energy_conversion": "divide mW_bins by 360000 for Wh",
                  "power_conversion": "divide mW_x60 by 60000 for W"},
        "june_fit": {"factor": fitted, "binding_day": at, "binding_second": when},
        "summary": summaries, "days": day_table, "windows": rows,
    }


def freeze_payload(plan):
    return {"version": plan["version"], "before_first_ramp_comparison": True,
            "files_sha256": {path: digest(HERE / path) for path in FROZEN}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    freeze = HERE / "freeze.json"
    if args.action == "freeze":
        with freeze.open("xb") as stream:
            stream.write(encoded(freeze_payload(plan)))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == freeze_payload(plan), "external pin and frozen files")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()
        with (out / "first-attempt.json").open("xb") as stream:
            stream.write(encoded({"freeze_sha256": pin, "exclusive": True}))
    result = encoded(calculate(plan, pin))
    dest = out / "study.json"
    if args.action == "capture":
        with dest.open("xb") as stream:
            stream.write(result)
    else:
        require(result == dest.read_bytes(), "byte-identical scientific replay")
    print(json.dumps({"status": "PASS", "freeze_sha256": pin, "study_sha256": digest(dest)}))


if __name__ == "__main__":
    main()
