"""Verify physical dispatch at the downstream integer-string stock thresholds."""

import argparse
from fractions import Fraction as Q
import gzip
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
PARENT = HERE.with_name("pv-slew-stock-reoptimization-v1.1")
RECEIPT = OWNER/"docs/results/2026/12-02/pv-slew-stock-reoptimization-verification.json"
SCREEN = ROOT/"energy-orchestration/successors/solar-hakadi-string-count-v1/results/study.json"
SCREEN_RECEIPT = ROOT/"energy-orchestration/docs/results/2026/12-02/solar-hakadi-string-count-verification.json"
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"
sys.path.insert(0, str(PARENT))
import run_split as split
from run_split import Analysis, claim, decompress, digest, encoded, load, need, suggest


def bind():
    plan = load(HERE/"protocol.json")
    need(digest(RECEIPT) == plan["parent_receipt_sha256"] and digest(SCREEN_RECEIPT) == plan["string_count_receipt_sha256"],
         "pinned solar and string-count verification")
    solar, counts = load(RECEIPT), load(SCREEN_RECEIPT)
    for r in (solar, counts):
        need(r["status"] == r["independent_audit"]["status"] == "PASS" and r["byte_identical_replay"]
             and r["study_sha256"] == r["independent_audit"]["study_sha256"], "verified source result")
    need(all(digest(ROOT/p) == h for p, h in solar["files_sha256_from_research_root"].items())
         and digest(SCREEN) == counts["study_sha256"], "same solar source exports and string thresholds")
    p, inputs, base, upper, previous, failed, method = split.bind()
    saved = load(PARENT/"results/study.json")
    screen = load(SCREEN)
    need(load(PARENT/"freeze.json") == method and digest(PARENT/"freeze.json") == solar["freeze_sha256"]
         and digest(PARENT/"results/study.json") == solar["study_sha256"]
         and digest(PARENT/"results/proposals.json.gz") == solar["proposal_sha256"]
         and screen["freeze_sha256"] == counts["freeze_sha256"]
         and saved["minimum_capacity_Wh"][1] == screen["AC_deliverable_cases_Wh"]["rescheduled_witness"]
         and Q(screen["AC_discharge_W"]) == Q(saved["AC_converter_W"]) == 1015
         and Q(screen["discharge_efficiency"]) == Q(9, 10), "same stock boundary and loss model")
    quantum = Q(plan["capacity_quantum_Wh"])
    trials = []
    for entry in plan["targets"]:
        rate, n = entry["rate"], entry["strings"]
        rows = screen["rates"][rate]["stock_thresholds_by_string_count"]
        _, cutoff, lo, hi = next(r for r in rows if r[0] == n)
        floor = Q(lo)
        capacity = (floor//quantum)*quantum
        need(0 < capacity <= floor <= Q(hi), "conservative series stock threshold")
        trials.append(entry | {"power_admissible_cutoff_mV": cutoff, "stock_threshold_Wh": list(map(Q, (lo, hi))),
                                "capacity_Wh": capacity, "opening_Wh": Q(plan["opening_fraction"])*capacity})
    need(0 < trials[0]["capacity_Wh"] < trials[1]["capacity_Wh"] < Q(saved["minimum_capacity_Wh"][1]), "ordered targets below the parent witness")
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "string_count_receipt_sha256": plan["string_count_receipt_sha256"], "screen_sha256": counts["study_sha256"],
              "files_sha256": {f: digest(HERE/f) for f in ("README.md", "protocol.json", "run_threshold.py")}}
    return p | plan, inputs, base, upper, previous, failed, saved, trials, freeze


def restore(analysis, parent, failed):
    results = []
    proposals = decompress(PARENT/"results/proposals.json.gz")
    for t, records in zip(analysis.plan["capacity_and_opening_Wh"], proposals, strict=True):
        results.append(analysis.incorporate(tuple(map(Q, t)), records))
    mark = {k: parent[k] for k in ("study", "freeze_sha256")}
    need(encoded(analysis.result(mark, results, failed)) == encoded(parent), "exact parent witness restored")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--proposal-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, inputs, base, upper, previous, failed, parent, targets, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh series threshold study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned threshold method")
    mark = {"study": plan["study"], "freeze_sha256": args.freeze_sha256}
    first, study, archive = (OUT/f for f in ("first-attempt.json", "study.json", "proposals.json.gz"))
    if args.action == "capture":
        OUT.mkdir()
        claim(first, mark)
        captured = []
    else:
        need(load(first) == mark and digest(study) == args.study_sha256 and digest(archive) == args.proposal_sha256,
             "pinned first threshold capture")
        captured = decompress(archive)
        need(len(captured) == len(targets), "complete trial roster")
    analysis = Analysis(plan, inputs, base, upper, previous, literal=args.action == "audit")
    restore(analysis, parent, failed)
    rounds = []
    for i, t in enumerate(targets):
        c, o = t["capacity_Wh"], t["opening_Wh"]
        now = split.joint.summary(analysis.rows)[0]
        if args.action == "capture":
            records = []
            if now > c:
                for k in analysis.missing(c, o):
                    proposal = suggest(analysis, k, c, o)
                    records.append(proposal)
                    print(f"{c} Wh {k} solver {proposal['solver_status']}", flush=True)
            captured.append(records)
            with (OUT/f"trial-{i+1}.json.gz").open("xb") as writer:
                writer.write(gzip.compress(encoded(records), mtime=0))
        else:
            records = captured[i]
        if now <= c:
            need(not records, "a prior witness serves this threshold")
            rounds.append({"action": "reused_witness", "supported_capacity_Wh": now})
        else:
            rounds.append({"action": "split_feasibility"} | analysis.incorporate((c, o), records))
    value = analysis.result(mark, rounds, failed)
    bound = value["minimum_capacity_Wh"][1]
    value["targets"] = [t | {"dispatch_witness_meets_threshold": bound <= t["stock_threshold_Wh"][0]} for t in targets]
    value["parent_capacity_Wh"] = Q(parent["minimum_capacity_Wh"][1])
    if args.action == "capture":
        with archive.open("xb") as writer:
            writer.write(gzip.compress(encoded(captured), mtime=0))
        claim(study, value)
        print(digest(archive), digest(study))
    else:
        need(study.read_bytes() == encoded(value), "same threshold adjudication")
        if args.action == "audit":
            print(encoded({"status": "PASS", "study_sha256": args.study_sha256, "runs_checked": value["runs"],
                           "minimum_capacity_Wh": value["minimum_capacity_Wh"],
                           "closing_stock_steps_checked": analysis.close_all(value),
                           "targets_met": [t["rate"] for t in value["targets"] if t["dispatch_witness_meets_threshold"]]}).decode(), end="")
        else:
            print(args.study_sha256)


if __name__ == "__main__":
    main()
