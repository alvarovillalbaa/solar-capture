"""Replay the chronological bands study from the accepted ten-second tape."""

import argparse
from collections import Counter, defaultdict
from datetime import date, timedelta
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from typing import NamedTuple

from bands import History, calibrate, deviation_score, fit, forecast, observed_history, require, score, template


HERE = Path(__file__).resolve().parent
FILES = ("README.md", "protocol.json", "bands.py", "run.py")


class Window(NamedTuple):
    second: int
    history: History
    target: tuple


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def source_data(plan):
    origin = HERE.parent / plan["source"]
    freeze = load(origin / "freeze.json")
    require(digest(origin / "freeze.json") == plan["source_freeze_sha256"]
            and freeze["version"] == plan["source_version"], "accepted source projection freeze")
    for name in ("protocol.json", "power.csv.gz", "run.py", "intake.py"):
        require(digest(origin / name) == freeze["files_sha256"][name], f"unchanged projection input {name}")
    require(freeze["files_sha256"]["power.csv.gz"] == plan["source_projection_sha256"], "same source projection")
    source_plan = load(origin / "protocol.json")
    sys.path.insert(0, str(origin))
    parent = runpy.run_path(str(origin / "run.py"))
    return source_plan, parent["read_projection"](source_plan)


def make_day(observations, plan):
    step = plan["step_s"]
    span = step * plan["steps"]
    threshold = plan["recent_range_W"] * 1000
    complete = []
    missing_history = missing_target = 0
    for t in range(span, 86400, span):
        history = tuple(observations.get(stamp) for stamp in range(t - span, t, step))
        if None in history:
            missing_history += 1
            continue
        feature = observed_history(history, threshold)
        target = tuple(observations.get(stamp) for stamp in range(t, t + span, step))
        if None in target:
            missing_target += 1
            continue
        complete.append(Window(t, feature, target))
    return complete, {"complete_windows": len(complete), "missing_history": missing_history,
                      "missing_target_after_complete_history": missing_target}


def admitted_days(plan):
    source_plan, (observations, input_counts) = source_data(plan)
    first = date.fromisoformat(source_plan["source_months"][0] + "-01")
    parts = {"development": {}, "calibration": {}, "holdout": {}}
    dispositions = {}
    for j in range(92):
        day = first + timedelta(days=j)
        key = day.isoformat()
        require(key[:7] in source_plan["source_months"], "same source date span")
        which = "development" if key <= plan["development_end"] else (
            "calibration" if key <= plan["calibration_end"] else "holdout"
        )
        require(which != "holdout" or key[:7] in plan["holdout_months"], "frozen chronological splits")
        candidates, counts = make_day(observations[day], plan)
        require(sum(counts.values()) == 287 and candidates, "known daily grid and some scored windows")
        dispositions[key] = {"split": which, **counts}
        parts[which][key] = candidates
    require([len(v) for v in parts.values()] == [15, 15, 62], "fixed whole-day partitions")
    return parts, dispositions, input_counts


def aggregates(records, denominator, steps, step_s):
    issued = [result for _, result in records if result is not None]
    widths = sorted(s.midpoint_width_scaled_mW for s in issued)
    n = len(widths)
    result = {
        "windows": len(records), "issued": n, "refusals": len(records) - n,
        "fully_covered_windows": sum(s.covered_bins == steps for s in issued),
        "covered_bins": sum(s.covered_bins for s in issued),
        "energy_covered_windows": sum(s.energy_covered for s in issued),
    }
    if n:
        result.update({
            "median_midpoint_width_W": Fraction(widths[(n - 1) // 2] + widths[n // 2], 2000 * denominator),
            "mean_energy_width_Wh": Fraction(step_s * sum(s.energy_width_scaled_mW_bins for s in issued),
                                             3_600_000 * denominator * n),
        })
    return result


def evaluate(plan, holdout, fits, fitted_scales):
    outputs = {}
    day_records = {day: {} for day in holdout}
    calibration_checks = 0
    caps = {name: watts * 1000 if watts is not None else None for name, watts in plan["caps_W"].items()}
    active = plan["active_W"] * 1000
    steps = plan["steps"]
    step_s = plan["step_s"]
    for arm, model in fits.items():
        multiplier = fitted_scales[arm]["multiplier"]
        den = multiplier.denominator
        results_by_cap = defaultdict(list)
        covered_days = Counter()
        for day, windows in holdout.items():
            results = defaultdict(list)
            for window in windows:
                history, target = window.history, window.target
                widths = template(model, history)
                raw = score(target, forecast(history, widths, multiplier, None), den, 14)
                passes = raw.covered_bins == steps
                require(passes == (deviation_score(history, target, widths) <= multiplier),
                        "rank score and exact bands agree")
                for name, cap in caps.items():
                    capped = forecast(history, widths, multiplier, cap)
                    observed = score(target, capped, den, 14) if capped is not None else None
                    if observed is not None:
                        require((observed.covered_bins == steps) == (passes and (cap is None or max(target) <= cap))
                                and observed.midpoint_width_scaled_mW <= raw.midpoint_width_scaled_mW
                                and observed.energy_width_scaled_mW_bins <= raw.energy_width_scaled_mW_bins,
                                "cap algebra and equal point information")
                    results[name].append((window, observed))
                    calibration_checks += 1
            by_cap = {}
            for name, records in results.items():
                total = aggregates(records, den, steps, step_s)
                covered_days[name] += total["fully_covered_windows"] == total["windows"]
                by_cap[name] = {
                    **total,
                    "miss_starts_s": [w.second for w, s in records if s is not None and s.covered_bins != steps],
                    "cap_refusal_starts_s": [w.second for w, s in records if s is None],
                }
                results_by_cap[name].extend(records)
            day_records[day][arm] = by_cap
        outputs[arm] = {
            name: {
                "whole_covered_days": covered_days[name],
                "all": aggregates(records, den, steps, step_s),
                "active": aggregates([(w, s) for w, s in records if max(w.target) >= active], den, steps, step_s),
            }
            for name, records in results_by_cap.items()
        }
    cap_diagnostics = {
        name: {
            "anchor_above_cap": sum(w.history.center_mW > cap for day in holdout.values() for w in day),
            "some_target_above_cap": sum(max(w.target) > cap for day in holdout.values() for w in day),
            "target_bins_above_cap": sum(y > cap for day in holdout.values() for w in day for y in w.target),
        }
        for name, cap in caps.items() if cap is not None
    }
    return outputs, day_records, cap_diagnostics, calibration_checks


def calculate(plan, pin):
    require((plan["steps"], plan["step_s"]) == (30, 10), "fixed five-minute temporal grid")
    parts, dispositions, counts = admitted_days(plan)
    models, supporting = fit([w for rows in parts["development"].values() for w in rows], plan)
    scales = calibrate(models, parts["calibration"], Fraction(plan["probability_rank"]))
    summary, days, diagnostics, checks = evaluate(plan, parts["holdout"], models, scales)
    constant, adaptive = (summary[arm]["headroom"] for arm in ("constant", "conditioned"))
    primary = (
        adaptive["active"]["median_midpoint_width_W"] < constant["active"]["median_midpoint_width_W"]
        and adaptive["whole_covered_days"] >= constant["whole_covered_days"]
    )
    return {
        "version": plan["version"], "freeze_sha256": pin, "source_projection_sha256": plan["source_projection_sha256"],
        "source_counts": counts, "source_dispositions": dispositions, "development_regime_counts": supporting,
        "windows_per_split": {part: sum(len(rows) for rows in sample.values()) for part, sample in parts.items()},
        "heldout_days": len(parts["holdout"]), "target_and_cap_checks": checks,
        "fitted_widths_mW": models, "calibration": scales, "cap_diagnostics": diagnostics,
        "primary_conditioned_meets_width_and_day_coverage": primary, "summary": summary, "heldout_day_scores": days,
    }


def freeze_payload(plan):
    return {"version": plan["version"], "before_first_causal_forecast_study": True,
            "files_sha256": {name: digest(HERE / name) for name in FILES}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    freeze = HERE / "freeze.json"
    if args.action == "freeze":
        with freeze.open("xb") as out:
            out.write(encoded(freeze_payload(plan)))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == freeze_payload(plan), "frozen inputs and external pin")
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
        require(dest.read_bytes() == result, "byte-identical causal replay")
    print(json.dumps({"status": "PASS", "freeze_sha256": pin, "study_sha256": digest(dest)}))


if __name__ == "__main__":
    main()
