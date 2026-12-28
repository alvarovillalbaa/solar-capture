"""Recheck the 55-string threshold with a headroom-derived common opening."""

import argparse
from fractions import Fraction as Q
import gzip
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PRIOR = HERE.with_name("pv-slew-hakadi-threshold-v1")
OWNER = HERE.parents[1]
ROOT = OWNER.parent
RECEIPT = OWNER/"docs/results/2026/12-02/pv-slew-hakadi-threshold-first-verification.json"
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"
sys.path.insert(0, str(PRIOR))
import run_threshold as first
from run_threshold import Analysis, claim, decompress, digest, encoded, load, need, suggest


def bind():
    plan = load(HERE/"protocol.json")
    pin = plan["parent_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned first threshold verification")
    proof = load(RECEIPT)
    need(proof["status"] == proof["independent_audit"]["status"] == "PASS"
         and proof["byte_identical_replay"] and proof["independent_audit"]["targets_met"] == ["1"]
         and all(digest(ROOT/p) == h for p, h in proof["files_sha256_from_research_root"].items()),
         "same audited threshold attempt")
    old, inputs, base, upper, proposals, failed, parent, targets, old_method = first.bind()
    dirs = PRIOR/"results"
    previous = load(dirs/"study.json")
    first_archive = decompress(dirs/"proposals.json.gz")
    need(digest(dirs/"study.json") == proof["study_sha256"] and digest(dirs/"proposals.json.gz") == proof["proposal_sha256"]
         and old_method == load(PRIOR/"freeze.json") and digest(PRIOR/"freeze.json") == proof["freeze_sha256"]
         and first_archive[1] == []
         and all(tuple(r["case"]) == tuple(plan["headroom_anchor"]) for r in first_archive[0] if r["solver_status"] != 0)
         and sum(r["solver_status"] == 2 for r in first_archive[0]) == 1, "same failed centered-opening case and 1C witness")
    method = {"study": plan["study"], "parent_receipt_sha256": pin,
              "files_sha256": {f: digest(HERE/f) for f in ("README.md", "protocol.json", "run_refined.py")}}
    return old | plan, inputs, base, upper, proposals, failed, parent, targets, previous, first_archive[0], method


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--proposal-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, inputs, base, upper, proposals, failed, parent, targets, previous, initial, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh headroom-based threshold study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned headroom-based method")
    mark = {"study": plan["study"], "freeze_sha256": args.freeze_sha256}
    study, attempt, archive = (OUT/f for f in ("study.json", "first-attempt.json", "proposals.json.gz"))
    if args.action == "capture":
        OUT.mkdir()
        claim(attempt, mark)
    else:
        need(load(attempt) == mark and digest(study) == args.study_sha256 and digest(archive) == args.proposal_sha256,
             "pinned headroom-based first capture")
    analysis = Analysis(plan, inputs, base, upper, proposals, literal=args.action == "audit")
    first.restore(analysis, parent, failed)
    low, high = targets
    capacity = low["capacity_Wh"]
    round1 = analysis.incorporate((capacity, low["opening_Wh"]), initial)
    prior_bound = first.split.joint.summary(analysis.rows)[0]
    round2 = {"action": "reused_witness", "supported_capacity_Wh": prior_bound}
    prior_marker = {k: previous[k] for k in ("study", "freeze_sha256")}
    rebuilt = analysis.result(prior_marker, [{"action": "split_feasibility"} | round1, round2], failed)
    need(all(encoded(v) == encoded(previous[k]) for k, v in rebuilt.items())
         and low["stock_threshold_Wh"][0] < prior_bound <= high["capacity_Wh"],
         "prior thresholds exactly restored")
    anchor = tuple(plan["headroom_anchor"])
    need(anchor not in analysis.paths, "headroom anchor remains the retained source schedule")
    headroom = Q(analysis.rows[anchor]["headroom_floor_Wh"])
    quantum = Q(plan["capacity_quantum_Wh"])
    opening = ((capacity-headroom)//quantum)*quantum
    need(0 < opening < capacity and analysis.fits(analysis.rows[anchor], capacity, opening),
         "opening leaves exact headroom in the anchor")
    if args.action == "capture":
        records = []
        for key in analysis.missing(capacity, opening):
            proposal = suggest(analysis, key, capacity, opening)
            records.append(proposal)
            print(f"{capacity} Wh at {opening} Wh opening {key} solver {proposal['solver_status']}", flush=True)
        for name, value in (("trial-1.json.gz", records), ("proposals.json.gz", [records])):
            with (OUT/name).open("xb") as writer:
                writer.write(gzip.compress(encoded(value), mtime=0))
    else:
        records, = decompress(archive)
    round3 = analysis.incorporate((capacity, opening), records)
    value = analysis.result(mark, [round3], failed)
    supported = value["minimum_capacity_Wh"][1]
    value |= {"headroom_anchor": anchor, "headroom_Wh": headroom, "prior_capacity_Wh": prior_bound,
              "targets": [t | {"dispatch_witness_meets_threshold": supported <= t["stock_threshold_Wh"][0]} for t in targets]}
    if args.action == "capture":
        claim(study, value)
        print(digest(archive), digest(study))
    else:
        need(study.read_bytes() == encoded(value), "same headroom trial and exact stock result")
        if args.action == "audit":
            print(encoded({"status": "PASS", "study_sha256": args.study_sha256, "runs_checked": value["runs"],
                           "minimum_capacity_Wh": value["minimum_capacity_Wh"],
                           "closing_stock_steps_checked": analysis.close_all(value),
                           "targets_met": [t["rate"] for t in value["targets"] if t["dispatch_witness_meets_threshold"]]}).decode(), end="")
        else:
            print(args.study_sha256)


if __name__ == "__main__":
    main()
