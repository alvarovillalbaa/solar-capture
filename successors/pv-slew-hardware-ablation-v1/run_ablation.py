"""Certify residual export losses after removing modeled hardware limits."""

import argparse
from collections import Counter
from fractions import Fraction as Q
import gzip
import json
from pathlib import Path
from statistics import median_low
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-slew-free-dispatch-v1")
sys.path.insert(0, str(PARENT))
import run_dispatch as previous
from run_dispatch import WH, claim, days, digest, encoded, load, need, raw_traces
from certificates import upper_export

RECEIPT = OWNER / "docs/results/2026/11-28/pv-slew-free-dispatch-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
ARCHIVE = OUT / "proposals.json.gz"
FILES = ("README.md", "protocol.json", "run_ablation.py", "capture_ablation.py", "audit_ablation.py")


def bind():
    plan = load(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["free_dispatch_receipt_sha256"], "pinned above-cap receipt")
    receipt = load(RECEIPT)
    pins = receipt["files_sha256"]
    need(receipt["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in pins.items()),
         "same audited prior dispatch")
    old, ramp, source, compact, clipping, stock, ratings, prior, _, method = previous.bind()
    prefix = f"successors/{PARENT.name}/"
    _, parent, proposals = previous.verified_inputs(method, pins[prefix + "freeze.json"],
                                                   pins[prefix + "results/study.json"], pins[prefix + "results/proposals.json.gz"])
    need(old["efficiencies"] == plan["efficiencies"] and old["arm"] == "above_cap" and len(prior["rows"]) == 100
         and all(p["open"] == 0 and p["all_full_recoveries"] + p["all_exclusions"] == 100
                 and p["all_exclusions"] == plan["expected_exclusions"][eta] for eta, p in parent["summary"].items()),
         "all above-cap runs classified at the same three efficiencies")
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["free_dispatch_receipt_sha256"],
              "files_sha256": {p: digest(HERE / p) for p in FILES}}
    return plan, old, (ramp, source, compact, clipping, stock, ratings, parent, proposals), freeze


def ratings_for(raw, baseline, arm):
    cap, step, power, capacity, initial, extra = baseline
    if arm in ("converter_relaxed", "both_relaxed"):
        power = max(cap, max(raw))
        need(power >= baseline[2], "converter ablation enlarges capacity")
    if arm in ("stock_relaxed", "both_relaxed"):
        initial = sum(raw)
        capacity = 2 * initial
        need(initial >= baseline[4] and capacity - initial >= baseline[3] - baseline[4],
             "old schedules fit after translation of both endpoint stocks")
    return cap, step, power, capacity, initial, extra


def affected(plan, context, observed):
    _, _, _, _, stock, baseline, parent, proposals = context
    raw_cases = {(day, start): raw for day, start, raw, _ in raw_traces(observed, stock["rows"])}
    need(len(raw_cases) == 100, "complete 100-run geometry")
    for row, suggestion in zip(parent["rows"], proposals["cases"], strict=True):
        if row["classification"] != "EXCLUDED":
            need(row["classification"] == "FULL", "unchanged accepted timetable")
            continue
        day, start, eta = row["case"]
        raw = raw_cases[day, start]
        target = sum(min(baseline[0], g) for g in raw)
        need(row["case"] == suggestion["case"] and row["target_mW_bins"] == target
             and row["sample_count"] == len(raw) and suggestion["status"] == "PROPOSED",
             "same exclusion, trajectory and cap-only energy")
        for arm in plan["arms"]:
            yield [day, start, eta, arm], raw, ratings_for(raw, baseline, arm), target, row, suggestion


def balance(weights, count, eta):
    triples = [weights[i:i+3] for i in range(0, 3 * count, 3)]
    den = eta.denominator
    potentials = [den * (top + charge) + discharge for top, charge, discharge in triples]
    anchor = median_low(potentials)
    fixed = []
    for (top, charge, _), v in zip(triples, potentials, strict=True):
        a = top * anchor // v if v else 0
        b = charge * anchor // v if v else 0
        fixed.extend((a, b, anchor - den * (a + b)))
    return fixed + weights[3 * count:]


def duals(case, old, suggestion, original):
    key, raw, ratings, _, _, _ = case
    eta = Q(key[2])
    denominator = old["dual_denominator"]
    output = {}
    for name, trial in (("captured", suggestion), ("parent", original)):
        if trial["status"] != "PROPOSED":
            continue
        weights = trial["dual_integers"]
        output[name] = upper_export(raw, ratings, eta, weights, denominator)
        if key[3] != "converter_relaxed":
            output[f"{name}_cyclic"] = upper_export(raw, ratings, eta, balance(weights, len(raw), eta), denominator)
    return output


def evaluate(plan, old, context, captured, marker):
    ramp, _, compact, clipping, _, _, parent, _ = context
    rows = []
    for case, suggestion in zip(affected(plan, context, days(ramp, compact, clipping)), captured["cases"], strict=True):
        key, raw, ratings, target, original, original_proposal = case
        need(key == suggestion["case"] and suggestion["status"] in ("PROPOSED", "FAILED"), "same frozen hardware case")
        fallback = {"witness_loss_Wh": original["feasible_loss_upper_Wh"], "necessary_loss_Wh": 0}
        result = previous.adjudicate(old, raw, target, fallback, ratings, Q(key[2]), suggestion)
        certificates = duals(case, old, suggestion, original_proposal)
        lower = max(Q(0), (target - min(certificates.values())) / WH)
        upper = result["feasible_loss_upper_Wh"]
        need(0 <= lower <= upper, "certified hardware-specific loss enclosure")
        rows.append({"case": key, "proposal_status": suggestion["status"], "upper_export_certificates_mW_bins": certificates,
                     **result, "universal_loss_lower_Wh": lower,
                     "classification": "FULL" if upper == 0 else ("EXCLUDED" if lower > 0 else "OPEN")})
    return marker | {"rows": rows, "summary": aggregate(plan, parent, rows)}


def aggregate(plan, parent, rows):
    report = {}
    for eta in plan["efficiencies"]:
        baseline = parent["summary"][eta]
        lower, upper = [Q(baseline[f"seasonal_loss_{k}_Wh"]) for k in ("lower", "upper")]
        row = report[eta] = {"baseline_loss_Wh": [lower, upper], "baseline_full_runs": baseline["all_full_recoveries"]}
        for arm in plan["arms"]:
            selected = [x for x in rows if x["case"][2:] == [eta, arm]]
            counts = Counter(x["classification"] for x in selected)
            lo, hi = [sum(Q(x[k]) for x in selected) for k in ("universal_loss_lower_Wh", "feasible_loss_upper_Wh")]
            need(len(selected) == plan["expected_exclusions"][eta] and lo <= upper, "full paired run cohort")
            row[arm] = {"loss_Wh": [lo, hi], "improvement_vs_baseline_Wh": [max(Q(0), lower - hi), upper - lo],
                        "classifications_among_affected": counts, "width_target_met": hi - lo <= Q(plan["seasonal_width_target_Wh"])}
    return report


def admit(method, pin):
    need(digest(FREEZE) == pin and load(FREEZE) == method, "pinned hardware-ablation method")
    return {"study": method["study"], "freeze_sha256": pin}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "replay", "audit"))
    for p in ("freeze", "study", "proposal"):
        cli.add_argument(f"--{p}-sha256")
    args = cli.parse_args()
    plan, old, context, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh ablation capture")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    marker = admit(method, args.freeze_sha256)
    result = OUT / "study.json"
    need(load(OUT / "first-attempt.json") == marker and digest(result) == args.study_sha256
         and digest(ARCHIVE) == args.proposal_sha256, "pinned hardware-ablation outcome and proposals")
    with gzip.open(ARCHIVE, "rt", encoding="utf-8") as stream:
        captured = json.load(stream)
    need(captured["study"] == plan["study"], "same proposal roster")
    if args.action == "replay":
        need(result.read_bytes() == encoded(evaluate(plan, old, context, captured, marker)), "byte-identical ablation replay")
        print(args.study_sha256)
    else:
        from audit_ablation import audit
        out = audit(plan, old, context, captured, load(result), marker)
        sys.stdout.buffer.write(encoded(out | marker | {"study_sha256": args.study_sha256,
                                                       "proposal_sha256": args.proposal_sha256}))


if __name__ == "__main__":
    main()
