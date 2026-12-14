"""Score paired PV maps and solve exact reference-power tie thresholds."""

import argparse
from bisect import bisect_right
from collections import defaultdict
from fractions import Fraction as Q
from itertools import combinations, product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-sparse-lab-transfer-v1")
RECEIPT = OWNER / "docs/results/2026/12-02/pv-sparse-lab-transfer-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_ranking.py", "audit_ranking.py")

sys.path.insert(0, str(PARENT))
import run_tri as parent
from run_tri import BOOK, card, digest, encoded, load, read_grid, records, require, save, screen


def bind():
    plan = load(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    require(digest(RECEIPT) == pin, "pinned sparse-matrix verification")
    receipt = load(RECEIPT)
    require(receipt["status"] == receipt["independent_audit"]["status"] == "PASS" and receipt["exact_replay"],
            "accepted predecessor replay and audit")
    for path, expected in receipt["files_sha256"].items():
        source = OWNER / path
        require(source.resolve() == source and source.is_relative_to(OWNER) and digest(source) == expected,
                "unchanged predecessor input")
    study, lab, power, method = parent.bind()
    outcome = PARENT / "results/study.json"
    require(digest(parent.FREEZE) == receipt["freeze_sha256"] and load(parent.FREEZE) == method
            and digest(outcome) == receipt["study_sha256"]
            and load(PARENT / "results/first-attempt.json") == {"study": study["study"], "freeze_sha256": receipt["freeze_sha256"]},
            "exact first sparse-matrix capture")
    freeze = {"study": plan["study"], "parent_receipt_sha256": pin,
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return plan, study, lab, power, load(outcome), freeze


def rank_groups(plan):
    return ["all", "rectangular", "triangle_added", *(
        f"g{g}_t{t}" for g, t in product(range(len(plan["irradiance_breaks_W_m2"])+1),
                                         range(len(plan["back_temperature_breaks_C"])+1))
    )]


def first_tie(pairs, axes):
    height, slope, events = Q(0), 0, defaultdict(int)
    for (u, v), sign in zip(pairs, axes, strict=True):
        a, b = sign*u, sign*v
        height += abs(a)-abs(b)
        slope += 2*(int(a <= 0)-int(b <= 0))
        if a > 0:
            events[a] += 2
        if b > 0:
            events[b] -= 2
    radius = Q(0)
    if height == 0:
        return radius
    for next_radius, change in sorted(events.items()):
        next_height = height+slope*(next_radius-radius)
        if height*next_height <= 0:
            return radius-height/slope
        radius, height = next_radius, next_height
        slope += change
    require(slope == 0, "all residual knots crossed at end of sweep")
    return None


def tie_stats(pairs):
    delta = sum(abs(a)-abs(b) for a, b in pairs)
    independent = [(1 if b >= a else -1)*(1 if delta <= 0 else -1) for a, b in pairs]
    return {"delta_MAE_W": delta/len(pairs), "per_reading_tie_W": first_tie(pairs, independent),
            "common_tie_W": {"raise_reference": first_tie(pairs, [1]*len(pairs)),
                             "lower_reference": first_tie(pairs, [-1]*len(pairs))}}


def evaluate(plan, source, lab, power, previous, marker):
    month = source["score_month"]
    measurements = list(records(OWNER / source["months"][month], month))
    grid = read_grid(BOOK, power["workbook_sheet"], lab["matrix_cells"], lab["published_blank_cells"])
    predictions = screen(measurements, grid, card(power))
    prior = previous["runs"][month]
    require([[i, role] for i, _, role, _, _ in predictions] == prior["ledger"], "same complete August dispositions")
    models = source["models"]
    gains = [Q(previous["gains"][model]) for model in models]
    groups = {name: [] for name in rank_groups(plan)}
    for (i, _, g, t, _), (address, _, role, y, vector) in zip(measurements, predictions, strict=True):
        require(i == address, "original sample address")
        if vector is None:
            continue
        a = bisect_right(plan["irradiance_breaks_W_m2"], g)
        b = bisect_right(plan["back_temperature_breaks_C"], t)
        residuals = [x*gain-y for x, gain in zip(vector, gains, strict=True)]
        for name in ("all", role, f"g{a}_t{b}"):
            groups[name].append((i, residuals))

    comparisons = {}
    for name, rows in groups.items():
        comparisons[name] = {"source_rows": [i for i, _ in rows]}
        if not rows:
            continue
        columns = list(zip(*(values for _, values in rows), strict=True))
        mae = {model: sum(map(abs, values))/len(values) for model, values in zip(models, columns, strict=True)}
        if name in ("rectangular", "triangle_added"):
            require(all(value == Q(prior["comparison"][name]["july_gain"][model]["MAE_W"]) for model, value in mae.items()),
                    "same calibrated August MAEs as parent")
        comparisons[name].update({"MAE_W": mae, "pairs": {
            f"{models[a]}-{models[b]}": tie_stats(tuple(zip(columns[a], columns[b], strict=True)))
            for a, b in combinations(range(len(models)), 2)
        }})
    return marker | {"runs": comparisons, "parent_total_rows": len(predictions), "gains": previous["gains"]}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh ranking robustness study")
        save(FREEZE, method)
        print(digest(FREEZE))
        return
    require(digest(FREEZE) == args.freeze_sha256 and load(FREEZE) == method, "pinned ranking robustness method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        save(first, marker)
        save(result, evaluate(*inputs, marker))
        print(digest(result))
        return
    require(load(first) == marker and digest(result) == args.study_sha256, "pinned first ranking result")
    if args.action == "replay":
        require(result.read_bytes() == encoded(evaluate(*inputs, marker)), "byte-identical ranking replay")
        print(args.study_sha256)
    else:
        from audit_ranking import audit
        proof = audit(*inputs, load(result), marker)
        sys.stdout.buffer.write(encoded(proof | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
