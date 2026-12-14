"""Freeze and replay exact Tallinn AC export cap comparisons."""

import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

from clipping import accumulate, curve, histograms


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-ten-second-ramps-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/pv-ten-second-ramps-verification.json"
FILES = ("README.md", "protocol.json", "clipping.py", "run.py", "audit.py", "tests/test_clipping.py")


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encoded(data):
    return (json.dumps(data, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False) + "\n").encode()


def bind(plan):
    need(digest(RECEIPT) == plan["ramp_receipt_sha256"], "pinned Tallinn source receipt")
    receipt = load(RECEIPT)
    need(receipt["status"] == "PASS" and receipt["dataset_doi"] == plan["dataset_doi"]
         and receipt["projection_sha256"] == plan["projection_sha256"] == digest(PARENT / "power.csv.gz"),
         "accepted measured archive and projection")
    need(digest(PARENT / "freeze.json") == receipt["freeze_sha256"]
         and digest(PARENT / "results/study.json") == receipt["study_sha256"], "unchanged accepted parent study")
    for name, expected in load(PARENT / "freeze.json")["files_sha256"].items():
        need(digest(PARENT / name) == expected, f"unchanged parent file {name}")
    spec = importlib.util.spec_from_file_location("bound_tallinn_ramps", PARENT / "run.py")
    parent = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(PARENT))
    try:
        spec.loader.exec_module(parent)
    finally:
        sys.path.pop(0)
    return receipt, parent


def study(plan, pin, bound):
    receipt, parent = bound
    old = load(PARENT / "protocol.json")
    need((plan["source_months"], plan["native_seconds"], 300) ==
         (old["source_months"], old["native_seconds"], old["coarse_seconds"]), "same parent cohorts and cadence")
    daily, input_counts = parent.read_projection(old)
    source = parent.groups(old, daily)
    need(input_counts["projected_bins"] == receipt["scientific_checks"]["projected_bins"]
         and sum(len(windows) for _, _, _, windows in source) == receipt["scientific_checks"]["complete_windows"]
         and sum(missing for _, missing, _, _ in source) == receipt["scientific_checks"]["missing_windows"],
         "unchanged parent source roster")
    sizes = (1, *(seconds // plan["native_seconds"] for seconds in plan["aggregate_seconds"]))
    need(sizes == (1, 6, 30, 90), "fixed nested time scales")
    plan_caps = plan["registered_caps_W"]
    buckets = {month: histograms(sizes) for month in plan["source_months"]}
    rosters = {}
    for clock, _, _, windows in source:
        by_origin = {w.second: w.bins for w in windows}
        counters = rosters.setdefault(clock[:7], {"days": 0, "accepted_quarter_hours": 0,
                                                  "rejected_quarter_hours": 0})
        counters["days"] += 1
        for t in range(0, 86400 - 900, 900):
            groups = [by_origin.get(t + step) for step in (0, 300, 600)]
            if None in groups:
                counters["rejected_quarter_hours"] += 1
                continue
            need(groups[0][-1] == groups[1][0] and groups[1][-1] == groups[2][0],
                 "contiguous source windows")
            data = tuple(value for block in groups for value in block[:-1])
            accumulate(buckets[clock[:7]], data, sizes)
            counters["accepted_quarter_hours"] += 1
    all_months = histograms(sizes)
    for by_resolution in buckets.values():
        for size in sizes:
            all_months[size].update(by_resolution[size])
    all_rosters = {key: sum(c[key] for c in rosters.values()) for key in next(iter(rosters.values()))}
    rosters["summer"] = all_rosters
    buckets["summer"] = all_months
    findings = {key: {**rosters[key], **curve(h, sizes, plan_caps)} for key, h in buckets.items()}
    return {"study": plan["study"], "freeze_sha256": pin, "dataset_doi": plan["dataset_doi"],
            "inherited_complete_five_minutes": receipt["scientific_checks"]["complete_windows"],
            "source_projection_counts": input_counts,
            "primary_cap_W": plan["primary_cap_W"], "periods": findings}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    args = cli.parse_args()
    plan = load(HERE / "protocol.json")
    sources = bind(plan)
    freeze = HERE / "freeze.json"
    baseline = {"study": plan["study"], "before_first_cap_intersection": True,
                "files_sha256": {name: digest(HERE / name) for name in FILES}}
    if args.action == "freeze":
        with freeze.open("xb") as stream:
            stream.write(encoded(baseline))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    need(digest(freeze) == pin and load(freeze) == baseline, "external pin and unchanged protocol")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()

    def retain(name, body):
        path, data = out / name, encoded(body)
        if args.action == "capture":
            with path.open("xb") as writer:
                writer.write(data)
        else:
            need(path.read_bytes() == data, f"byte-identical replay {name}")

    retain("first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    result = study(plan, pin, sources)
    retain("study.json", result)
    print(json.dumps({"status": "PASS", "matched_quarter_hours": result["periods"]["summer"]["accepted_quarter_hours"],
                      "study_sha256": digest(out / "study.json")}))


if __name__ == "__main__":
    main()
