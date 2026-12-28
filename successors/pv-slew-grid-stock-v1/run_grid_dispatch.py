"""Try lower exact TalTech stock witnesses at the cutoff-grid limits."""

import argparse
from fractions import Fraction as Q
import gzip
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
PRIOR = HERE.with_name("pv-slew-hakadi-threshold-v1.1")
PARENT = OWNER / "docs/results/2026/12-02/pv-slew-hakadi-threshold-verification.json"
CONSUMER = ROOT / "energy-orchestration/docs/results/2026/12-03/solar-hakadi-grid-stock-verification.json"
SCREEN = ROOT / "energy-orchestration/successors/solar-hakadi-grid-stock-v1/results/study.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
KEYS = ("rate_C", "strings", "grid_mV", "extra_halfwidth_uV")

sys.path.insert(0, str(PRIOR))
import run_refined as refined
from run_refined import Analysis, claim, decompress, digest, encoded, load, need, suggest


def bind():
    plan = load(HERE / "protocol.json")
    parent, consumer = load(PARENT), load(CONSUMER)
    need(digest(PARENT) == plan["parent_receipt_sha256"] and parent["status"] == parent["independent_audit"]["status"] == "PASS"
         and parent["byte_identical_replay"], "pinned exact previous solar dispatch")
    need(digest(CONSUMER) == plan["consumer_receipt_sha256"] and consumer["status"] == "PASS"
         and consumer["producer_json_only"] and consumer["exact_replay"] and consumer["verified_grid_cases"] == 60,
         "pinned cutoff-grid feasibility join")
    source_files = {ROOT / name: pin for name, pin in parent["files_sha256_from_research_root"].items()}
    need(consumer["files_sha256"][str(SCREEN.relative_to(ROOT))] == consumer["study_sha256"], "same joined resource summary")
    source_files.update({PARENT: digest(PARENT), CONSUMER: digest(CONSUMER), SCREEN: consumer["study_sha256"]})
    for path, pin in source_files.items():
        need(path.resolve() == path and path.is_relative_to(ROOT) and ".git" not in path.relative_to(ROOT).parts
             and digest(path) == pin, "confined pinned dispatch input")
    *inputs, method = refined.bind()
    certified = load(PRIOR / "results/study.json")
    screen = load(SCREEN)
    need(load(PRIOR / "freeze.json") == method and certified["freeze_sha256"] == parent["freeze_sha256"]
         and digest(PRIOR / "results/study.json") == parent["study_sha256"]
         and digest(PRIOR / "results/proposals.json.gz") == parent["proposal_sha256"], "same certified prior solar result")
    need(screen["dispatch_capacity_Wh"] == certified["minimum_capacity_Wh"] and screen["AC_discharge_W"] == certified["AC_converter_W"]
         and screen["freeze_sha256"] == consumer["freeze_sha256"], "same export service and AC boundary")
    quantum = Q(plan["capacity_quantum_Wh"])
    targets = []
    for key in plan["targets"]:
        row, = [r for r in screen["rows"] if all(r[x] == key[x] for x in KEYS)]
        stock = Q(row["maximum_robust_AC_stock_Wh"][0])
        capacity = (stock//quantum)*quantum
        need(row["status"] == "dispatch_open" and Q(certified["minimum_capacity_Wh"][0]) <= capacity <= stock,
             "consumer limit is between necessary and sufficient capacity")
        targets.append(key | {"available_AC_Wh": row["maximum_robust_AC_stock_Wh"], "trial_capacity_Wh": capacity})
    capacities = [x["trial_capacity_Wh"] for x in targets]
    need(capacities == sorted(set(capacities), reverse=True) and capacities[0] < Q(certified["minimum_capacity_Wh"][1]),
         "each trial improves on the prior sufficient witness")
    freeze = {"study": plan["study"], "source_sha256": {str(p.relative_to(ROOT)): h for p, h in source_files.items()},
              "files_sha256": {name: digest(HERE / name) for name in ("README.md", "protocol.json", "run_grid_dispatch.py")}}
    return (plan, inputs, certified, screen, targets), freeze


def restore(inputs, certified, literal):
    plan, context, base, upper, proposals, failed, parent, targets, _, initial = inputs
    analysis = Analysis(plan, context, base, upper, proposals, literal=literal)
    refined.first.restore(analysis, parent, failed)
    capacity = targets[0]["capacity_Wh"]
    analysis.incorporate((capacity, targets[0]["opening_Wh"]), initial)
    before_trial = analysis.rows[tuple(certified["headroom_anchor"])]["headroom_floor_Wh"]
    need(Q(before_trial) == Q(certified["headroom_Wh"]), "same literal opening anchor")
    archive, = decompress(PRIOR / "results/proposals.json.gz")
    opening = Q(certified["split_trials"][0]["candidate_opening_Wh"])
    restored = analysis.incorporate((capacity, opening), archive)
    marker = {k: certified[k] for k in ("study", "freeze_sha256")}
    proof = analysis.result(marker, [restored], failed)
    need(all(encoded(value) == encoded(certified[k]) for k, value in proof.items()), "reconstruct the complete previous witness")
    return analysis, failed


def evaluate(plan, inputs, certified, screen, targets, marker, recorded=None, literal=False):
    analysis, failed = restore(inputs, certified, literal)
    anchor = tuple(plan["headroom_anchor"])
    headroom = Q(certified["headroom_Wh"])
    quantum = Q(plan["capacity_quantum_Wh"])
    trials = []
    capture = []
    if recorded is not None:
        need(len(recorded) == len(targets), "full registered trial archive")
    for index, target in enumerate(targets):
        capacity = target["trial_capacity_Wh"]
        opening = ((capacity-headroom)//quantum)*quantum
        need(0 < opening < capacity and analysis.fits(analysis.rows[anchor], capacity, opening), "common opening preserves the headroom anchor")
        if recorded is None:
            records = []
            for case in analysis.missing(capacity, opening):
                record = suggest(analysis, case, capacity, opening)
                records.append(record)
                print(f"{float(capacity):.3f} Wh {case} solver {record['solver_status']}", flush=True)
            with (OUT / f"trial-{index+1}.json.gz").open("xb") as stream:
                stream.write(gzip.compress(encoded(records), mtime=0))
        else:
            records = recorded[index]
        capture.append(records)
        trial = analysis.incorporate((capacity, opening), records)
        trials.append({"target": target, "trial": trial, "remaining_cases": analysis.missing(capacity, opening)})
    result = analysis.result(marker, trials, failed)
    upper = result["minimum_capacity_Wh"][1]
    need(result["minimum_capacity_Wh"][0] == Q(certified["minimum_capacity_Wh"][0]) and upper <= Q(certified["minimum_capacity_Wh"][1])
         and result["maximum_run_shortfall_Wh"] <= Q(analysis.plan["target_shortfall_Wh_per_run"]), "preserve lower bound, previous witness and service")
    newly_certified = [{**{k: row[k] for k in KEYS}, "stock_lower_Wh": row["maximum_robust_AC_stock_Wh"][0],
                        "programmed_cutoff_uV": row["programmed_cutoff_uV"]} for row in screen["rows"]
                       if row["status"] == "dispatch_open" and Q(row["maximum_robust_AC_stock_Wh"][0]) >= upper]
    result |= {"prior_capacity_Wh": Q(certified["minimum_capacity_Wh"][1]), "headroom_anchor": anchor, "headroom_Wh": headroom,
               "newly_certified_grid_cases": newly_certified}
    return result, capture, analysis


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    cli.add_argument("--proposal-sha256")
    args = cli.parse_args()
    inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh grid-limited solar dispatch")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and load(FREEZE) == method, "pinned grid-limited solar dispatch method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, result, archive = (OUT / name for name in ("first-attempt.json", "study.json", "proposals.json.gz"))
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        value, proposals, _ = evaluate(*inputs, marker)
        with archive.open("xb") as stream:
            stream.write(gzip.compress(encoded(proposals), mtime=0))
        claim(result, value)
        print(digest(result), digest(archive))
        return
    need(load(first) == marker and digest(result) == args.study_sha256 and digest(archive) == args.proposal_sha256,
         "pinned first dispatch result and numerical proposals")
    value, _, analysis = evaluate(*inputs, marker, decompress(archive), literal=args.action == "audit")
    need(encoded(value) == result.read_bytes(), "byte-identical exact dispatch witness replay")
    if args.action == "audit":
        sys.stdout.buffer.write(encoded({"status": "PASS", "study_sha256": args.study_sha256, "proposal_sha256": args.proposal_sha256,
                                        "runs_checked": value["runs"], "closing_stock_steps_checked": analysis.close_all(value),
                                        "minimum_capacity_Wh": value["minimum_capacity_Wh"],
                                        "newly_certified_grid_cases": len(value["newly_certified_grid_cases"])}))
    else:
        print(args.study_sha256)


if __name__ == "__main__":
    main()
