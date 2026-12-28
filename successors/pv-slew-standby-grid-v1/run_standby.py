"""Certify standby headroom for fixed TalTech exports and a retuning relaxation."""

import argparse
from collections import defaultdict
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
PRIOR = HERE.with_name("pv-slew-grid-stock-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/pv-slew-grid-stock-first-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(PRIOR))
import run_grid_dispatch as dispatch
from run_grid_dispatch import claim, decompress, digest, encoded, load, need
from run_lossy_stock import WH, greatest, increments, prefix_bounds, profiles


def bind():
    plan = load(HERE / "protocol.json")
    pin = plan["grid_dispatch_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned grid-stock proof")
    proof = load(RECEIPT)
    need(proof["status"] == proof["independent_audit"]["status"] == "PASS"
         and proof["byte_identical_replay"] and proof["independent_audit"]["runs_checked"] == 100,
         "verified original dispatch and resource limits")
    sources = proof["files_sha256_from_research_root"] | {str(RECEIPT.relative_to(ROOT)): pin}
    for path, expected in sources.items():
        src = ROOT / path
        need(src.is_relative_to(ROOT) and src.resolve() == src and digest(src) == expected, "confined pinned prior inputs")
    inputs, method = dispatch.bind()
    study = PRIOR / "results/study.json"
    archive = PRIOR / "results/proposals.json.gz"
    need(load(PRIOR / "freeze.json") == method and proof["freeze_sha256"] == digest(PRIOR / "freeze.json")
         and digest(study) == proof["study_sha256"] and digest(archive) == proof["proposal_sha256"],
         "pinned dispatch and proposals")
    files = ("protocol.json", "README.md", "run_standby.py", "audit_standby.py", "verify_export.py")
    freeze = {"study": plan["study"], "source_sha256": sources,
              "files_sha256": {name: digest(HERE / name) for name in files}}
    return plan, inputs, load(study), decompress(archive), freeze


def restore(inputs, prior, proposals, literal):
    marker = {k: prior[k] for k in ("study", "freeze_sha256")}
    value, _, analysis = dispatch.evaluate(*inputs, marker, recorded=proposals, literal=literal)
    need(encoded(value) == encoded(prior), "reconstruct exact accepted grid-stock dispatch")
    paths = {}
    for k, _, den, gaps, _ in profiles(analysis.inputs, independently=literal):
        if k in analysis.paths:
            path, scale, _ = analysis.paths[k]
        else:
            path, scale = increments(gaps, den, analysis.eta, Q(analysis.power, 1000))
        need(len(path) == len(analysis.raw[k]) and k not in paths, "matched native bins in each fixed export")
        paths[k] = path, scale
    need(len(paths) == len(analysis.rows) == 100, "complete fixed-export roster")
    return analysis, paths


def capacities(prior):
    values = defaultdict(list)
    values[Q(prior["minimum_capacity_Wh"][1])] = []
    for row in prior["newly_certified_grid_cases"]:
        values[Q(row["stock_lower_Wh"])].append({k: row[k] for k in (*dispatch.KEYS, "programmed_cutoff_uV")})
    need(sum(map(len, values.values())) == 6, "six verified smaller-count cutoff settings")
    return sorted(values.items())


def segment(case, start, stop):
    return {"run": case, "start": start, "stop": stop}


def stock_summary(paths, draw, bins_per_hour):
    drain = draw / bins_per_hour
    a = b = depth = Q(0)
    prefix = suffix = interval = None
    terminal = None
    for key, (path, scale) in paths.items():
        unit = scale * drain.denominator
        loss = drain.numerator * scale
        end = len(path)
        values, (u, v, (i, j)) = prefix_bounds(x*drain.denominator-loss for x in path)
        opening, headroom, span, gain = (Q(v, unit) for v in values)
        if prefix is None or opening > a:
            a, prefix = opening, segment(key, 0, u)
        if suffix is None or headroom > b:
            b, suffix = headroom, segment(key, v, end)
        if interval is None or span > depth:
            depth, interval = span, segment(key, i, j)
        if terminal is None or gain < terminal[0]:
            terminal = gain, segment(key, 0, end)
    return max(a+b, depth), a, b, depth, terminal, (prefix, suffix), (interval,)


def original_energy(paths, spans):
    energy = Q(0)
    duration = 0
    for item in spans:
        a, b = item["start"], item["stop"]
        path, scale = paths[tuple(item["run"])]
        energy += Q(sum(path[a:b]), scale)
        duration += b-a
    return energy, duration


def maximum_draw(paths, capacity, bins_per_hour, terminal, summarized):
    draw, proof = terminal, {"kind": "cycle", "intervals": []}
    while True:
        stock, a, b, depth, (gain, cycle), pair, local = summarized(draw)
        need(gain >= 0, "standby cycle constraint")
        if stock <= capacity:
            if not proof["intervals"]:
                proof["intervals"] = [cycle]
            return {"maximum_standby_W": draw, "common_opening_interval_Wh": [a, capacity-b], "limiting_cut": proof}
        kind, spans = ("interval", local) if depth > a+b else ("shared_opening", pair)
        energy, length = original_energy(paths, spans)
        lower = (capacity+energy)*bins_per_hour/length
        need(0 <= lower < draw, "a witnessed affine stock cut strictly lowers the standby bound")
        draw, proof = lower, {"kind": kind, "intervals": spans}


def relaxed_bound(analysis, bins_per_hour):
    bounds = []
    for key, raw in analysis.raw.items():
        _, roof = greatest([min(analysis.cap, g+analysis.power) for g in raw], analysis.ramp)
        within = [min(u, g) for u, g in zip(roof, raw, strict=True)]
        free = sum(min(u, max(0, g-analysis.power)) for g, u in zip(raw, within, strict=True))
        desired = analysis.energy[key][1]
        need(0 <= desired <= sum(roof), "original service floor lies below the pointwise ramp envelope")
        paid = max(Q(0), desired-free)
        charge = min(paid, sum(within)-free)
        original = analysis.eta*sum(min(g, analysis.power) for g in raw)
        usable = original-analysis.eta*charge-(paid-charge)
        bounds.append((usable*bins_per_hour/(WH*len(raw)), key))
    bound, limiting = min(bounds)
    return {"standby_upper_W": bound, "limiting_run": limiting}


def evaluate(plan, inputs, prior, proposals, marker):
    analysis, paths = restore(inputs, prior, proposals, literal=False)
    bins = Q(3600, plan["interval_s"])
    summaries = {}

    def summary(draw):
        if draw not in summaries:
            summaries[draw] = stock_summary(paths, draw, bins)
        return summaries[draw]

    terminal = min(Q(sum(path)*bins, scale*len(path)) for path, scale in paths.values())
    need(terminal >= 0 and summary(Q(0))[0] == Q(prior["minimum_capacity_Wh"][1]), "exact prior capacity at zero standby")
    limits = [{"capacity_Wh": limit, "settings": settings} | maximum_draw(paths, limit, bins, terminal, summary)
              for limit, settings in capacities(prior)]
    sweep = []
    for draw in map(Q, plan["draw_W"]):
        stock, a, b, _, (gain, cycle), _, _ = summary(draw)
        sweep.append({"draw_W": draw, "capacity_Wh": stock if gain >= 0 else None,
                      "common_opening_interval_Wh": [a, stock-b] if gain >= 0 else None,
                      "minimum_unclipped_gain_Wh": gain, "minimum_gain_run": cycle["run"]})
    bound = relaxed_bound(analysis, bins)
    need(bound["standby_upper_W"] >= terminal, "relaxation must contain the retained cyclic schedules")
    return marker | {"runs": len(paths), "fixed_profiles_cycle_upper_W": terminal,
                     "retuned_cycle_relaxation": bound, "capacity_limits": limits, "sweep": sweep}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, inputs, prior, proposals, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh standby experiment")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned standby study method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(study, evaluate(plan, inputs, prior, proposals, marker))
        print(digest(study))
        return
    need(load(first) == marker and digest(study) == args.study_sha256, "pinned standby result")
    if args.action == "replay":
        need(study.read_bytes() == encoded(evaluate(plan, inputs, prior, proposals, marker)), "byte-identical standby replay")
        print(args.study_sha256)
    else:
        from audit_standby import audit
        sys.stdout.buffer.write(encoded(audit(plan, inputs, prior, proposals, load(study), marker)
                                        | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
