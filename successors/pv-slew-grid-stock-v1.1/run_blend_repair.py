"""Repair unresolved dispatch runs with exact mixtures of archived paths."""

import argparse
from collections import defaultdict
from fractions import Fraction as Q
import gzip
from itertools import combinations
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
PRIOR = HERE.with_name("pv-slew-grid-stock-v1")
PROOF = OWNER / "docs/results/2026/12-03/pv-slew-grid-stock-first-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(PRIOR))
import run_grid_dispatch as dispatch
from run_grid_dispatch import KEYS, claim, decompress, digest, encoded, load, need


def bind():
    plan = load(HERE / "protocol.json")
    parent = load(PROOF)
    need(digest(PROOF) == plan["parent_receipt_sha256"] and parent["status"] == parent["independent_audit"]["status"] == "PASS"
         and parent["byte_identical_replay"], "pinned first grid-stock dispatch and literal audit")
    pinset = {ROOT / n: h for n, h in parent["files_sha256_from_research_root"].items()}
    pinset[PROOF] = digest(PROOF)
    for path, digest_value in pinset.items():
        need(path.resolve() == path and path.is_relative_to(ROOT) and ".git" not in path.relative_to(ROOT).parts
             and digest(path) == digest_value, "confined pinned prior attempt")
    inputs, prior_method = dispatch.bind()
    result = PRIOR / "results/study.json"
    saved = load(result)
    archive = PRIOR / "results/proposals.json.gz"
    need(prior_method == load(PRIOR / "freeze.json") and parent["freeze_sha256"] == digest(PRIOR / "freeze.json") == saved["freeze_sha256"]
         and parent["study_sha256"] == digest(result) and parent["proposal_sha256"] == digest(archive),
         "same first dispatch calculation and archived outcomes")
    method = {"study": plan["study"], "source_sha256": {str(p.relative_to(ROOT)): h for p, h in pinset.items()},
              "files_sha256": {n: digest(HERE / n) for n in ("README.md", "protocol.json", "run_blend_repair.py")}}
    return (plan, inputs, saved, decompress(archive)), method


def bank(inputs, new_records):
    lineage = inputs[1]
    pool = defaultdict(list)
    for i, proposal in enumerate(lineage[4], 1):
        for key, path in zip(proposal["selected"], proposal["export_microwatts"], strict=True):
            pool[tuple(key)].append((f"joint-{i}", path))
    refined = dispatch.refined
    stages = (
        ("split", decompress(refined.first.PARENT / "results/proposals.json.gz")),
        ("threshold-first", [lineage[-1]]),
        ("threshold-refined", decompress(dispatch.PRIOR / "results/proposals.json.gz")),
        ("grid-first", new_records),
    )
    for label, trials in stages:
        for i, records in enumerate(trials, 1):
            for record in records:
                if record["solver_status"] == 0:
                    pool[tuple(record["case"])].append((f"{label}-{i}", record["export_microwatts"]))
    return pool


def candidate(analysis, case, paths, capacity, opening, weights):
    for name, path in paths:
        proof = analysis.checked(case, path)
        if proof and analysis.fits(proof[0], capacity, opening):
            return {"paths": [name], "weights": [Q(1)]}, proof
    for (name_a, left), (name_b, right) in combinations(paths, 2):
        for weight in weights:
            n, d = weight.numerator, weight.denominator
            blended = [((d-n)*a+n*b)//d for a, b in zip(left, right, strict=True)]
            proof = analysis.checked(case, blended)
            if proof and analysis.fits(proof[0], capacity, opening):
                return {"paths": [name_a, name_b], "weights": [1-weight, weight]}, proof
    return None, None


def evaluate(plan, inputs, before, previous_records, marker, literal):
    old_marker = {k: before[k] for k in ("study", "freeze_sha256")}
    value, _, analysis = dispatch.evaluate(*inputs, old_marker, previous_records, literal=literal)
    need(encoded(value) == encoded(before), "exact first outcomes restored before repair")
    paths = bank(inputs, previous_records)
    weights = tuple(map(Q, plan["right_path_weights"]))
    _, _, certified, screen, targets = inputs
    headroom = Q(certified["headroom_Wh"])
    quantum = Q(inputs[0]["capacity_quantum_Wh"])
    trials = []
    for target in targets:
        capacity = target["trial_capacity_Wh"]
        opening = ((capacity-headroom)//quantum)*quantum
        old_rows, old_paths = analysis.rows.copy(), analysis.paths.copy()
        prev, _, _ = dispatch.refined.first.split.joint.summary(old_rows)
        recipes = []
        for case in analysis.missing(capacity, opening):
            recipe, proof = candidate(analysis, case, paths[case], capacity, opening, weights)
            recipes.append({"case": case, "recipe": recipe})
            if proof is not None:
                analysis.rows[case], *analysis.paths[case] = proof
        supported, common, binding = dispatch.refined.first.split.joint.summary(analysis.rows)
        if supported > prev:
            analysis.rows, analysis.paths = old_rows, old_paths
            supported, common, binding = dispatch.refined.first.split.joint.summary(analysis.rows)
        trials.append({"trial_capacity_Wh": capacity, "trial_opening_Wh": opening, "candidates": recipes,
                       "remaining_at_trial_opening": analysis.missing(capacity, opening),
                       "supported_capacity_Wh": supported, "opening_interval_Wh": common, "binding_runs": binding})
    result = analysis.result(marker, trials, before["retained_joint_failure"])
    lower, upper = result["minimum_capacity_Wh"]
    need(lower == Q(before["minimum_capacity_Wh"][0]) and upper <= Q(before["minimum_capacity_Wh"][1])
         and result["maximum_run_shortfall_Wh"] <= Q(analysis.plan["target_shortfall_Wh_per_run"]), "preserve previous evidence and service")
    accepted = [{**{k: row[k] for k in KEYS}, "stock_lower_Wh": row["maximum_robust_AC_stock_Wh"][0],
                 "programmed_cutoff_uV": row["programmed_cutoff_uV"]} for row in screen["rows"]
                if row["status"] == "dispatch_open" and Q(row["maximum_robust_AC_stock_Wh"][0]) >= upper]
    result |= {"unrepaired_capacity_Wh": Q(before["minimum_capacity_Wh"][1]), "newly_certified_grid_cases": accepted}
    return result, trials, analysis


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    cli.add_argument("--proposal-sha256")
    args = cli.parse_args()
    inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh grid stock repair")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and load(FREEZE) == method, "pinned archival repair method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, result, archive = (OUT / name for name in ("first-attempt.json", "study.json", "proposals.json.gz"))
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
    else:
        need(load(first) == marker and digest(result) == args.study_sha256 and digest(archive) == args.proposal_sha256,
             "pinned first archival repair and recipes")
    value, trials, analysis = evaluate(*inputs, marker, literal=args.action == "audit")
    if args.action == "capture":
        for i, trial in enumerate(trials, 1):
            with (OUT / f"trial-{i}.json.gz").open("xb") as stream:
                stream.write(gzip.compress(encoded(trial), mtime=0))
        with archive.open("xb") as stream:
            stream.write(gzip.compress(encoded(trials), mtime=0))
        claim(result, value)
        print(digest(result), digest(archive))
        return
    need(encoded(value) == result.read_bytes() and encoded(trials) == encoded(decompress(archive)), "exact repaired witness and recipes")
    if args.action == "audit":
        sys.stdout.buffer.write(encoded({"status": "PASS", "study_sha256": args.study_sha256, "proposal_sha256": args.proposal_sha256,
                                        "runs_checked": value["runs"], "closing_stock_steps_checked": analysis.close_all(value),
                                        "minimum_capacity_Wh": value["minimum_capacity_Wh"],
                                        "newly_certified_grid_cases": len(value["newly_certified_grid_cases"])}))
    else:
        print(args.study_sha256)


if __name__ == "__main__":
    main()
