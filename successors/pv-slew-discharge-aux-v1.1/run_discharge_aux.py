"""Bound discharge-only auxiliary power and construct a ramp-safe export witness."""

import argparse
from fractions import Fraction as Q
from math import lcm
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
STANDBY = HERE.with_name("pv-slew-standby-grid-v1")
FAILED = HERE.with_name("pv-slew-discharge-aux-v1")
PARENT = OWNER / "docs/results/2026/12-03/pv-slew-standby-grid-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(STANDBY))
import run_standby as standby
from run_standby import WH, claim, digest, encoded, greatest, load, need, restore

BINS_PER_HOUR = 360
UW_PER_W = 1_000_000


def bind():
    plan = load(HERE / "protocol.json")
    pin = plan["standby_receipt_sha256"]
    need(digest(PARENT) == pin, "pinned continuous-standby proof")
    proof = load(PARENT)
    need(proof["status"] == proof["independent_audit"]["status"] == "PASS" and proof["byte_identical_replay"],
         "same verified measured runs and opening endpoints")
    sources = proof["files_sha256_from_research_root"] | {str(PARENT.relative_to(ROOT)): pin}
    failure_file = FAILED / "results/capture-failure.json"
    need(digest(failure_file) == plan["prior_failure_sha256"], "pinned first capture failure")
    failure = load(failure_file)
    first_method = load(FAILED / "freeze.json")
    need(failure["status"] == "FAILED" and not failure["scientific_outcome_written"], "first outcome preserved")
    lineage = {"freeze.json": failure["freeze_sha256"], "results/first-attempt.json": failure["first_attempt_sha256"],
               "results/capture-failure.json": plan["prior_failure_sha256"]} | first_method["files_sha256"]
    sources.update({str((FAILED / path).relative_to(ROOT)): value for path,value in lineage.items()})
    for path, expected in sources.items():
        src = ROOT / path
        need(src.is_relative_to(ROOT) and src.resolve() == src and digest(src) == expected, "confined pinned prior inputs")
    _, inputs, prior, proposals, before = standby.bind()
    saved = STANDBY / "results/study.json"
    need(load(STANDBY / "freeze.json") == before and digest(STANDBY / "freeze.json") == proof["freeze_sha256"]
         and digest(saved) == proof["study_sha256"], "pinned standby method and result")
    names = ("protocol.json", "README.md", "run_discharge_aux.py", "audit_discharge_aux.py", "verify_export.py")
    method = {"study": plan["study"], "source_sha256": sources,
              "files_sha256": {name: digest(HERE / name) for name in names}}
    return inputs, prior, proposals, load(saved), method


def threshold(levels, excess):
    previous = 0
    count = len(levels)
    for height in sorted(levels):
        removed = count*(height-previous)
        if excess <= removed:
            return previous+Q(excess, count)
        excess -= removed
        previous = height
        count -= 1
    raise ValueError("required cone lift exceeds its positive influence")


def discharge_requirement(raw, cap, ramp, power, floor, eta):
    _, roof = greatest([min(cap, g+power) for g in raw], ramp)
    _, off_curve = greatest([min(cap, g) for g in raw], ramp)
    slack = sum(roof)-floor
    need(slack >= 0, "registered service floor below the export roof")
    radius = cap//ramp
    mandatory = []
    optional = []
    discharge = Q(0)
    for i, g in enumerate(raw):
        if roof[i] <= g:
            continue
        levels = [v for j in range(max(0,i-radius), min(len(raw),i+radius+1))
                  if (v := roof[j]-g-ramp*abs(j-i)) > 0]
        influence = sum(levels)
        if influence > slack:
            mandatory.append(influence)
            discharge += threshold(levels, influence-slack)
        else:
            optional.append(influence)
    uncovered = max(Q(0), floor-sum(off_curve))
    remaining = uncovered-sum(mandatory)
    count = len(mandatory)
    for influence in sorted(optional, reverse=True):
        if remaining <= 0:
            break
        remaining -= influence
        count += 1
    need(remaining <= 0, "cone count relaxation contains the admitted schedules")
    max_gain = eta*(sum(raw)-floor) - (1-eta)*discharge
    need(max_gain >= 0, "existing service is admitted at zero auxiliary draw")
    bound = max_gain*BINS_PER_HOUR/(WH*count) if count else None
    return {"mandatory_discharge_bins": len(mandatory), "discharge_bins_lower": count,
            "unavoidable_discharge_Wh": discharge/WH, "no_storage_shortfall_Wh": uncovered/WH,
            "retuned_upper_W": bound}


def prepare_projection(raw, path, scale, cap, eta):
    """Use integer export units per mW, including whole microwatts."""
    den = lcm(scale*eta.numerator, 1000)
    generation = [g*den for g in raw]
    charge_factor = den//(scale*eta.numerator)*WH*eta.denominator
    discharge_factor = den//scale*WH
    limits = [g - inc*charge_factor if inc >= 0 else g - inc*discharge_factor
              for g, inc in zip(generation, path, strict=True)]
    return generation, [min(e, cap*den) for e in limits], den


def projection_card(prepared, ramp, draw_uw, floor):
    generation, limits, den = prepared
    amount = draw_uw*(den//1000)
    ceiling = [max(g, e-amount) if e > g else e for g,e in zip(generation, limits, strict=True)]
    _, out = greatest(ceiling, ramp*den)
    exported = Q(sum(out), den)
    return exported >= floor, (exported-floor)/WH, sum(e > g for g,e in zip(generation, out, strict=True))


def evaluate(inputs, prior, proposals, existing, marker):
    analysis, paths = restore(inputs, prior, proposals, literal=False)
    runs = []
    projected = {}
    frozen = []
    bounds = []
    cap, ramp, power, eta = analysis.cap, analysis.ramp, analysis.power, analysis.eta
    for key, raw in sorted(analysis.raw.items()):
        path, scale = paths[key]
        floor = analysis.energy[key][1]
        count = sum(x < 0 for x in path)
        if count:
            frozen.append((Q(sum(path)*BINS_PER_HOUR, scale*count), key))
        certificate = discharge_requirement(raw, cap, ramp, power, floor, eta)
        if certificate["retuned_upper_W"] is not None:
            bounds.append((certificate["retuned_upper_W"], key))
        runs.append({"run": key, "fixed_discharge_bins": count} | certificate)
        projected[key] = prepare_projection(raw, path, scale, cap, eta)
    limit, at = min(bounds)
    f_limit, f_at = min(frozen)
    need(0 <= f_limit <= limit and f_limit >= Q(existing["fixed_profiles_cycle_upper_W"]),
         "same stock and nested active-mode limits")
    lo, hi = 0, int(limit*UW_PER_W)+1
    ordering = [at, *(key for key in projected if key != at)]
    # A monotone feasibility test on the microwatt grid. Each run uses the
    # original capacity and openings because the increment never decreases.
    while hi-lo > 1:
        probe = (hi+lo)//2
        for i, key in enumerate(ordering):
            card = projection_card(projected[key], ramp, probe, analysis.energy[key][1])
            if not card[0]:
                ordering[0], ordering[i] = ordering[i], ordering[0]
                hi = probe
                break
        else:
            lo = probe
    witness = []
    omitted = []
    for key, prepared in projected.items():
        yes, margin, active = projection_card(prepared, ramp, lo, analysis.energy[key][1])
        need(yes, "constructive export meets the energy floor")
        witness.append({"run": key, "margin_Wh": margin, "discharge_bins": active})
        yes, margin, _ = projection_card(prepared, ramp, hi, analysis.energy[key][1])
        if not yes:
            omitted.append((margin, key))
    need(bool(omitted), "adjacent microwatt fails the construction")
    loss, row = min(omitted)
    return marker | {"runs": runs, "fixed_cycle_upper_W": f_limit, "fixed_limiting_run": f_at,
                     "retuned_upper_W": limit, "retuned_upper_run": at,
                     "witness_uW": lo, "witness": witness,
                     "next_uW": hi, "next_limiting_run": row, "next_margin_Wh": loss}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    inputs, prior, proposals, existing, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh discharge-auxiliary study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned discharge-auxiliary method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(study, evaluate(inputs, prior, proposals, existing, marker))
        print(digest(study))
        return
    need(load(first) == marker and digest(study) == args.study_sha256, "pinned discharge-auxiliary result")
    if args.action == "replay":
        need(study.read_bytes() == encoded(evaluate(inputs, prior, proposals, existing, marker)), "byte-identical retuned replay")
        print(args.study_sha256)
    else:
        from audit_discharge_aux import audit
        sys.stdout.buffer.write(encoded(audit(inputs, prior, proposals, existing, load(study), marker)
                                        | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
