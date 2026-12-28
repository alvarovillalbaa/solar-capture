"""Prove the capped-input optimum and compare against above-cap PV."""

import argparse
from fractions import Fraction as Q
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-slew-free-dispatch-v1")
sys.path.insert(0, str(PARENT))
import run_dispatch as previous
from run_dispatch import bind as bind_previous, claim, days, digest, encoded, load, need

FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
ARCHIVE = OUT / "proposals.ndjson.gz"
RECEIPT = OWNER / "docs/results/2026/11-28/pv-slew-free-dispatch-verification.json"
FILES = ("README.md", "protocol.json", "run_capped.py", "capture_capped.py")


def bind():
    registered = load(HERE / "protocol.json")
    plan, ramp, source, compact, clipping, stock, ratings, prior, corrected, parent = bind_previous()
    previous.marker(parent, registered["above_cap_freeze_sha256"])
    need(digest(RECEIPT) == registered["above_cap_receipt_sha256"], "pinned above-cap audit receipt")
    receipt = load(RECEIPT)
    need(receipt["status"] == "PASS" and all(digest(OWNER / path) == pin for path, pin in receipt["files_sha256"].items()),
         "unchanged above-cap study and recorded proof")
    reference_path = PARENT / "results/study.json"
    need(digest(reference_path) == registered["above_cap_study_sha256"], "pinned above-cap results")
    reference = load(reference_path)
    need(registered["efficiencies"] == plan["efficiencies"] and registered["arm"] == "capped", "matched efficiency and input arm")
    need(len(prior["rows"]) == 100 and all(100 - corrected["summary"]["capped"][k]["full_runs_witnessed"] == n
         for k, n in registered["expected_nonfull_runs_by_efficiency"].items()), "same complete run cohort")
    need(all(corrected["summary"][arm]["1"]["full_runs_witnessed"] == 100 for arm in ("above_cap", "capped")),
         "retained lossless controls in both arms")
    freeze = {"study": registered["study"], "projection_sha256": digest(source),
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return plan | registered, (ramp, source, compact, clipping, stock, ratings, prior, corrected, reference), freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and load(FREEZE) == freeze, "externally pinned capped dispatch method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def clipped(observed, cap):
    for label, roster in observed:
        yield label, [None if block is None else tuple(min(g, cap) for g in block) for block in roster]


def read_proposals():
    with gzip.open(ARCHIVE, "rt", encoding="utf-8") as stream:
        for line in stream:
            yield json.loads(line)


def comparison(plan, capped, above):
    result = {}
    for eta in plan["efficiencies"]:
        low, high = (Q(capped[eta][f"seasonal_loss_{k}_Wh"]) for k in ("lower", "upper"))
        a, b = (Q(above[eta][f"seasonal_loss_{k}_Wh"]) for k in ("lower", "upper"))
        need(low <= high and a <= b and a <= high, "overlapping model admissibility and valid seasonal enclosures")
        result[eta] = {"capped_loss_interval_Wh": [low, high], "above_cap_loss_interval_Wh": [a, b],
                       "additional_loss_interval_Wh": [max(Q(0), low - b), high - a],
                       "capped_width_target_met": high - low <= Q(plan["seasonal_width_target_Wh"])}
    return result


def compute(plan, inputs, marker):
    ramp, _, compact, clipping, stock, ratings, prior, corrected, above = inputs
    observed = clipped(days(ramp, compact, clipping), ratings[0])
    study = previous.compute(plan, observed, stock, ratings, prior, corrected, {"cases": read_proposals()}, marker)
    return study | {"paired_topology_comparison": comparison(plan, study["summary"], above["summary"])}


def audit(plan, inputs, study, marker):
    from audit_dispatch import audit as check_certificates
    from run_stock import literal_days

    _, source, compact, clipping, stock, ratings, prior, corrected, reference = inputs
    cap = ratings[0]
    observed = ((label, [None if block is None else tuple(g if g <= cap else cap for g in block) for block in roster])
                for label, roster in literal_days(source, compact, clipping))
    counts = check_certificates(plan, observed, stock, ratings, prior, corrected, {"cases": read_proposals()}, study, marker)
    need(counts["target_cases_checked"] == sum(plan["expected_nonfull_runs_by_efficiency"].values()), "full cap-only denominator")
    for eta, expected_count in plan["expected_nonfull_runs_by_efficiency"].items():
        pair = study["paired_topology_comparison"][eta]
        capped = [sum(Q(r[key]) for r in study["rows"] if r["case"][2] == eta)
                  for key in ("universal_loss_lower_Wh", "feasible_loss_upper_Wh")]
        raw = [Q(reference["summary"][eta][f"seasonal_loss_{k}_Wh"]) for k in ("lower", "upper")]
        difference = [max(0, capped[0] - raw[1]), capped[1] - raw[0]]
        need(all(list(map(Q, pair[key])) == x for key, x in (("capped_loss_interval_Wh", capped),
             ("above_cap_loss_interval_Wh", raw), ("additional_loss_interval_Wh", difference))) and
             pair["capped_width_target_met"] is (capped[1] - capped[0] <= Q(plan["seasonal_width_target_Wh"])) and
             sum(r["case"][2] == eta for r in study["rows"]) == expected_count, "exact paired-season comparison")
    return counts | {"paired_seasonal_comparisons_checked": len(plan["efficiencies"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "replay", "audit"))
    for pin in ("freeze", "study", "proposal"):
        parser.add_argument(f"--{pin}-sha256")
    args = parser.parse_args()
    plan, inputs, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh capped dispatch captures")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    path = OUT / "study.json"
    need(load(OUT / "first-attempt.json") == marker and digest(path) == args.study_sha256
         and digest(ARCHIVE) == args.proposal_sha256, "pinned capped capture and proposals")
    if args.action == "replay":
        need(encoded(compute(plan, inputs, marker)) == path.read_bytes(), "byte-identical capped replay")
        print(args.study_sha256)
    else:
        checks = audit(plan, inputs, load(path), marker)
        sys.stdout.buffer.write(encoded(checks | {"study_sha256": args.study_sha256, "proposal_sha256": args.proposal_sha256}))


if __name__ == "__main__":
    main()
