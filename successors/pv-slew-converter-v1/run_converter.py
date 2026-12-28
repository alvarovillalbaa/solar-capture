"""Bind the observed export-cohort evidence and replay converter lower cuts."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
import sys

from converter import solve


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-export-slew-v1")
RECEIPT = OWNER / "docs/results/2026/11-28/pv-export-slew-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("README.md", "protocol.json", "converter.py", "run_converter.py", "audit_converter.py",
         "tests/test_converter.py")

sys.path.insert(0, str(PARENT))
from run_slew import aggregate, bind as bind_slew, case_keys, claim, days, digest, encoded, greatest, load, name, need, runs
sys.path.pop(0)


def bind():
    protocol = load(HERE / "protocol.json")
    need(digest(RECEIPT) == protocol["parent_receipt_sha256"], "externally pinned parent slew receipt")
    receipt = load(RECEIPT)
    need(receipt["status"] == "PASS" and all(digest(OWNER / f) == h for f,h in receipt["files_sha256"].items()),
         "verified parent slew artifacts")
    plan, ramp, source, compact, clipping, parent_freeze = bind_slew()
    need(load(PARENT/"freeze.json") == parent_freeze, "pinned observation and admitted run code")
    baseline = load(PARENT/"results/study.json")
    audit = load(PARENT/"results/audit.json")
    need(baseline["freeze_sha256"] == digest(PARENT/"freeze.json") and audit["status"] == "PASS"
         and audit["study_sha256"] == digest(PARENT/"results/study.json")
         and audit["contiguous_runs_checked"] == protocol["source_runs"]
         and protocol["primary_key"] in baseline["periods"]["summer"]["cases"], "same audited slew study")
    freeze = {"study": protocol["study"], "parent_receipt_sha256": protocol["parent_receipt_sha256"],
              "projection_sha256": digest(source), "files_sha256": {p: digest(HERE/p) for p in FILES}}
    return protocol, plan, ramp, source, compact, clipping, baseline, freeze


def admitted(freeze, pin):
    need(digest(FREEZE) == pin and load(FREEZE) == freeze, "externally pinned converter method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def outcome(marker, pin):
    path = OUT/"study.json"
    need(load(OUT/"first-attempt.json") == marker and digest(path) == pin, "externally pinned converter outcome")
    return load(path)


def trace_cases(plan, observations):
    cases = case_keys(plan)
    for date, roster in observations:
        for start, native in runs(roster):
            clipped = {cap: tuple(min(x, cap*1000) for x in native) for cap in plan["export_caps_W"]}
            for key in cases:
                cap, ramp, seconds = key
                width = seconds // plan["native_seconds"]
                step, remainder = divmod(ramp*1000*width**2, 6)
                need(remainder == 0 and len(native) % width == 0, "exact retained aggregation and slew clock")
                yield date, start, key, aggregate(clipped[cap], width), cap*1000*width, step, width


def summarize(rows, baseline, plan):
    cases = {}
    parent = baseline["periods"]["summer"]["cases"]
    for key in map(name, case_keys(plan)):
        selected = [row for row in rows if row["case"] == key]
        power = max(row["converter_W"] for row in selected)
        limiting = [[row["date"], row["start_quarter"]] for row in selected if row["converter_W"] == power]
        low = min(row["relative_stock_Wh"][0] for row in selected)
        high = max(row["relative_stock_Wh"][1] for row in selected)
        caps = [row["relative_stock_Wh"][1]-row["relative_stock_Wh"][0] for row in selected]
        counts = dict.fromkeys(("pointwise", "lower_energy", "upper_energy"), 0)
        for row in selected:
            for kind, value in row["lower_cuts_W"].items():
                counts[kind] += value == row["converter_W"] > 0
        cap_only = Q(sum(row["available_mW_bins"] for row in selected), 360000)
        unbuffered = Q(sum(row["unbuffered_mW_bins"] for row in selected), 360000)
        need(cap_only == Q(parent[key]["cap_only_Wh"]) and unbuffered == Q(parent[key]["symmetric_Wh"]),
             "energy baselines match the retained run grid")
        cases[key] = {"common_min_converter_W": power, "positive_power_runs": sum(r["converter_W"]>0 for r in selected),
                      "limiting_runs": limiting if power else [], "binding_positive_cut_counts": counts,
                      "common_initial_stock_Wh": -low, "common_usable_witness_Wh": high-low,
                      "maximum_run_upper_Wh_at_run_power": max(caps),
                      "maximum_run_lower_Wh_at_run_power": max(r["capacity_lower_Wh_at_run_power"] for r in selected),
                      "cap_only_Wh": cap_only, "unbuffered_Wh": unbuffered, "recovered_Wh": cap_only-unbuffered}
    return cases


def compute(protocol, plan, observations, baseline, marker):
    rows = []
    for date, start, key, a, cap, step, width in trace_cases(plan, observations):
        _, q = greatest(a, step)
        _, complement = greatest(tuple(cap-x for x in a), step)
        p = [cap-x for x in complement]
        rows.append({"date": date, "start_quarter": start, "case": name(key), "bins": len(a),
                     "available_mW_bins": sum(a), "unbuffered_mW_bins": sum(q),
                     **solve(a, q, p, cap, width)})
    need(len(rows) == protocol["source_runs"]*len(case_keys(plan)), "complete registered converter matrix")
    results = summarize(rows, baseline, plan)
    for cap in plan["export_caps_W"]:
        for ramp in plan["slew_W_per_min"]:
            ratings = [results[name((cap, ramp, dt))]["common_min_converter_W"] for dt in plan["resolution_seconds"]]
            need(all(a>=b for a,b in zip(ratings, ratings[1:])), "aggregation cannot raise minimum converter power")
    return {"status": "PASS", **marker, "rows": rows, "cases": results}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    protocol, plan, ramp, _, compact, clipping, baseline, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh converter study version")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admitted(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT/"first-attempt.json", marker)
    else:
        outcome(marker, args.study_sha256)
    result = compute(protocol, plan, days(ramp, compact, clipping), baseline, marker)
    path = OUT/"study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encoded(result), "byte-identical converter replay")
    print(digest(path))


if __name__ == "__main__":
    main()
