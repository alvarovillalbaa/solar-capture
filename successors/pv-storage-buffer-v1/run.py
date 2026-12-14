"""Capture or reproduce the measured-tape ideal buffer comparison."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import json

from check import verify_buffer, verify_energies
from energy import envelopes, prefix_buffer, trapezoid
from observations import HERE, MATRIX, digest, inputs, load, read, require, runs


def encoded(data):
    return (json.dumps(data, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def calculate_run(group, plan):
    seconds = plan["seconds_per_link"]
    factors = plan["ramp_factors"]
    rate, energy = envelopes(group, seconds, Q(plan["ramp_floor_W_per_s"]), factors)
    verify_energies(group, seconds, rate, factors, energy)
    reference = sum(energy["linear"][0])
    arms = {}
    for name, powers in zip(plan["arms"], zip(*(row.forecasts for row in group), strict=True), strict=True):
        schedule = [trapezoid(link.left, power, seconds) for link, power in zip(group, powers, strict=True)]
        scores = {}
        for label, pair in energy.items():
            scores[label] = prefix_buffer(schedule, *pair)
            verify_buffer(schedule, pair, scores[label])
            require(label == "linear" or scores[label]["capacity_Wh"] >= scores["linear"]["capacity_Wh"],
                    "robust capacity encloses sample-linear case")
        arms[name] = {
            "scheduled_Wh": sum(schedule),
            "schedule_minus_linear_Wh": sum(schedule) - reference,
            "total_abs_power_error_W": sum(abs(link.right - power)
                                           for link, power in zip(group, powers, strict=True)),
            "buffers": scores,
        }
    return {
        "first_scored_edge": group[0].edge, "last_scored_edge": group[-1].edge,
        "left_source_label": group[0].left_label, "right_source_label": group[-1].right_label,
        "links": len(group), "seconds": len(group) * seconds, "sample_linear_Wh": reference,
        "modeled_ramp_1x_W_per_s": rate,
        "total_energy_limits_Wh": {label: list(map(sum, pair)) for label, pair in energy.items()},
        "arms": arms,
    }


def summarize(groups, names):
    if not groups:
        return {"runs": 0, "links": 0}
    total_links = sum(r["links"] for r in groups)
    summary = {}
    baseline = [r["arms"][names[0]] for r in groups]
    for name in names:
        records = [r["arms"][name] for r in groups]
        differences = [record["schedule_minus_linear_Wh"] for record in records]
        buffers = {}
        for case in records[0]["buffers"]:
            capacities = [row["buffers"][case]["capacity_Wh"] for row in records]
            comparisons = [a - b["buffers"][case]["capacity_Wh"]
                           for a, b in zip(capacities, baseline, strict=True)]
            largest = max(range(len(groups)), key=capacities.__getitem__)
            buffers[case] = {"mean_Wh": sum(capacities) / len(groups), "maximum_Wh": capacities[largest],
                             "maximum_run_first_edge": groups[largest]["first_scored_edge"],
                             "smaller_runs": sum(v < 0 for v in comparisons),
                             "equal_runs": sum(v == 0 for v in comparisons),
                             "larger_runs": sum(v > 0 for v in comparisons)}
        summary[name] = {
            "point_MAE_W": sum(row["total_abs_power_error_W"] for row in records) / total_links,
            "schedule_minus_linear_total_Wh": sum(differences),
            "mean_absolute_run_energy_error_Wh": sum(map(abs, differences)) / len(groups),
            "buffers": buffers,
        }
    return {"runs": len(groups), "links": total_links, "seconds": sum(r["seconds"] for r in groups),
            "sample_linear_Wh": sum(r["sample_linear_Wh"] for r in groups), "arms": summary}


def calculate(plan, pin):
    bundle = inputs(plan)
    links = read(plan, bundle)
    require(read(plan, bundle, independent=True) == links, "independently matched observations and all forecasts")
    groups = [calculate_run(group, plan) for group in runs(links)]
    summary = summarize(groups, plan["arms"])
    eligible = [group for group in groups if group["seconds"] >= plan["long_run_minimum_seconds"]]
    require(summary["links"] == len(links) and eligible, "complete run partition and nonempty long-run comparison")
    counts = {"links": len(links), "continuous_runs": len(groups), "long_runs": len(eligible),
              "independently_checked_forecasts": len(links) * len(plan["arms"]),
              "independently_integrated_envelopes": 2 * len(plan["ramp_factors"]) * len(links),
              "binding_buffer_certificates": len(groups) * len(plan["arms"]) * (len(plan["ramp_factors"]) + 1)}
    return {
        "status": "PASS", "version": plan["version"], "freeze_sha256": pin,
        "source": {"producer_version": bundle[0]["version"],
                   "producer_study_sha256": digest(MATRIX / "results/study.json"),
                   "matched_source_tape_sha256": sha256(encoded(links)).hexdigest(),
                   "source_month": plan["source_month"], "timestamps": "literal source labels",
                   "admission_counts": bundle[1]["counts"]},
        "units": {"power": "W DC", "buffer_and_energy": "Wh DC", "duration": "s", "ramp": "W/s"},
        "counts": counts,
        "summary": {"all_runs": summary, "one_hour_or_longer": summarize(eligible, plan["arms"])},
        "runs": groups,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("capture", "replay"))
    parser.add_argument("--freeze-sha256", required=True)
    args = parser.parse_args()
    pin = args.freeze_sha256
    manifest = load(HERE / "freeze.json")
    plan = load(HERE / "protocol.json")
    require(digest(HERE / "freeze.json") == pin and manifest["version"] == plan["version"]
            and manifest["before_first_calculation"], "externally pinned study")
    for path, sha in manifest["files_sha256"].items():
        require(digest(HERE / path) == sha, f"frozen file {path}")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()
        with (out / "first-attempt.json").open("xb") as f:
            f.write(encoded({"exclusive": True, "freeze_sha256": pin}))
    data = calculate(plan, pin)
    result = out / "study.json"
    if args.action == "capture":
        with result.open("xb") as f:
            f.write(encoded(data))
    else:
        require(result.read_bytes() == encoded(data), "byte-identical scientific replay")
    print(json.dumps({"status": "PASS", "scientific_sha256": digest(result),
                      "freeze_sha256": pin, "counts": data["counts"]}))


if __name__ == "__main__":
    main()
