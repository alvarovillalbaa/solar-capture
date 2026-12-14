"""Compute exact continuous stock and port ratings for measured support blocks."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-lab-daily-energy-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/pv-lab-daily-energy-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(PARENT))
import run_energy as parent
from run_energy import BOOK, FULL, card, digest, encoded, load, read_grid, records, require, save, screen


def bind():
    plan = load(HERE / "protocol.json")
    receipt = load(RECEIPT)
    pin = plan["parent_verification_sha256"]
    require(pin == digest(RECEIPT) and receipt["exact_replay"] and receipt["gitless"]
            and receipt["status"] == receipt["independent_audit"]["status"] == "PASS", "verified daily energy source")
    sources = receipt["files_sha256"] | {str(RECEIPT.relative_to(OWNER)): pin}
    for path, want in sources.items():
        src = OWNER / path
        require(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == want, "confined verified source")
    parent_plan, source, lab, power, sparse, _, method = parent.bind()
    previous = PARENT / "results/study.json"
    require(load(parent.FREEZE) == method and digest(parent.FREEZE) == receipt["freeze_sha256"]
            and digest(previous) == receipt["study_sha256"], "pinned daily energy study and method")
    files = ("README.md", "protocol.json", "run_balance.py", "audit_balance.py")
    frozen = {"study": plan["study"], "source_sha256": sources,
              "files_sha256": {name: digest(HERE / name) for name in files}}
    return plan, parent_plan, source, lab, power, sparse, load(previous), frozen


def blocks(points, spacing):
    block = []
    for left, right in pairwise(points):
        i, t, _, _, a = left
        j, u, _, _, b = right
        if j == i + 1 and t.date() == u.date() and (u - t).total_seconds() == spacing and a is not None and b is not None:
            if not block:
                block.append(left)
            block.append(right)
        elif block:
            yield block
            block = []
    if block:
        yield block


def measure(actual, reference, spacing, scenario):
    residual = [y - p for y, p in zip(actual, reference, strict=True)]
    require(scenario["reference_shift"] in {"zero", "block_mean"}, "registered reference shift")
    shift = Q(0)
    if scenario["reference_shift"] == "block_mean":
        shift = (sum(residual[1:-1]) + (residual[0] + residual[-1]) / 2) / (len(residual) - 1)
    shifted = [r - shift for r in residual]
    charge, discharge = [Q(scenario[f"{k}_efficiency"]) for k in ("charge", "discharge")]
    require(0 < charge <= 1 and 0 < discharge <= 1, "positive directional efficiencies")
    state = Q(0)
    knots = [(state, Q(0))]
    interior = []
    charged = discharged = Q(0)
    for index, (left, right) in enumerate(pairwise(shifted)):
        times = [(Q(0), left), (Q(spacing), right)]
        if left * right < 0:
            times.insert(1, (spacing * left / (left - right), Q(0)))
        for (start, a), (stop, b) in pairwise(times):
            dc_energy = (a + b) * (stop - start) / 7200
            if dc_energy >= 0:
                charged += dc_energy
                state += charge * dc_energy
            else:
                discharged -= dc_energy
                state += dc_energy / discharge
            if stop != spacing:
                interior.append((state, index * spacing + stop))
        knots.append((state, Q((index + 1) * spacing)))
    low, low_time = min(knots + interior)
    high, high_time = max(knots + interior, key=lambda x: (x[0], -x[1]))
    return {"reference_shift_W": shift, "minimum_reference_W": min(reference) + shift,
            "charged_DC_Wh": charged, "discharged_DC_Wh": discharged, "terminal_stock_change_Wh": state,
            "minimum_stock_change": {"Wh": low, "seconds_from_start": low_time},
            "maximum_stock_change": {"Wh": high, "seconds_from_start": high_time},
            "minimum_capacity_Wh": high - low, "knot_only_capacity_Wh": max(knots)[0] - min(knots)[0],
            "initial_stock_Wh": -low, "charge_rating_W": max(0, max(shifted)),
            "discharge_rating_W": max(0, -min(shifted)), "exact_cycle": state == 0}


def summaries(detailed, scale):
    result = {}
    for mode, models in detailed.items():
        result[mode] = {}
        for model, scenarios in models.items():
            result[mode][model] = {}
            for name, rows in scenarios.items():
                lo = min(row["minimum_stock_change"]["Wh"] for row in rows)
                hi = max(row["maximum_stock_change"]["Wh"] for row in rows)
                maximum = {}
                for key in ("minimum_capacity_Wh", "charge_rating_W", "discharge_rating_W"):
                    i, row = max(enumerate(rows), key=lambda x: x[1][key])
                    maximum[key] = {"value": row[key], "block_index": i}
                deficit = [r["minimum_capacity_Wh"] - r["knot_only_capacity_Wh"] for r in rows]
                drift = [r["terminal_stock_change_Wh"] * scale for r in rows]
                result[mode][model][name] = {"worst_block": maximum, "common_initial_stock_Wh": -lo,
                    "common_capacity_Wh": hi - lo, "minimum_reference_W": min(r["minimum_reference_W"] for r in rows),
                    "exact_cycles": sum(r["exact_cycle"] for r in rows), "total_terminal_stock_change_Wh_bounds":
                    [Q(sum(d.__floor__() for d in drift), scale), Q(sum(d.__ceil__() for d in drift), scale)],
                    "blocks_with_interior_capacity_gain":
                    sum(d > 0 for d in deficit), "largest_missed_capacity_Wh": max(deficit),
                    "largest_missed_capacity_block_index": deficit.index(max(deficit))}
    return result


def build(plan, parent_plan, source, lab, power, sparse, previous, marker):
    grid = read_grid(BOOK, power["workbook_sheet"], lab["matrix_cells"], lab["published_blank_cells"])
    month = source["score_month"]
    points = screen(records(OWNER / source["months"][month], month), grid, card(power))
    require([[i, role] for i, _, role, _, _ in points] == sparse["runs"][month]["ledger"], "same source-row support")
    spacing = parent_plan["reading_spacing_s"]
    groups = list(blocks(points, spacing))
    per_day = Counter()
    roster = []
    detail = {mode: {m: {name: [] for name in plan["scenarios"]} for m in source["models"]}
              for mode in parent_plan["calibration_modes"]}
    for group in groups:
        first, last = group[0], group[-1]
        day = first[1].date().isoformat()
        per_day[day] += len(group) - 1
        roster.append({"first_row": first[0], "last_row": last[0], "start": first[1].isoformat(),
                       "end": last[1].isoformat(), "spans": len(group) - 1})
        actual = [p[3] for p in group]
        for mode, projections in detail.items():
            gains = previous["calibration"][mode][FULL]["gains"]
            for j, (model, modeled) in enumerate(projections.items()):
                reference = [p[4][j] * Q(gains[model]) for p in group]
                for scenario, storage in plan["scenarios"].items():
                    modeled[scenario].append(measure(actual, reference, spacing, storage))
    daily = previous["full_calendar"]["point_power"]["per_date"]["all"]
    require(dict(per_day) == {d: rec["spans"] for d, rec in daily.items()}, "all registered August links")
    return marker | {"evaluation_month": month, "link_spacing_s": spacing, "blocks": roster, "results": detail,
                     "summaries": summaries(detail, plan["total_drift_units_per_Wh"])}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh PV balance study")
        save(FREEZE, method)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned PV balance method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        save(first, marker)
        save(study, build(*inputs, marker))
        print(digest(study))
        return
    require(load(first) == marker and digest(study) == args.study_sha256, "pinned PV balance outcome")
    if args.action == "replay":
        require(study.read_bytes() == encoded(build(*inputs, marker)), "byte-identical PV balance replay")
        print(args.study_sha256)
    else:
        from audit_balance import audit
        proof = audit(*inputs, load(study), marker)
        sys.stdout.buffer.write(encoded(proof | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
