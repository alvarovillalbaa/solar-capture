"""Compute exact paired PV ranking ties under an August temperature offset."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import combinations, pairwise, product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-lab-day-gain-v1")
RECEIPT = OWNER / "docs/results/2026/12-04/pv-lab-day-gain-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(PARENT))
import run_day_gain
from matrix import weights
from run_day_gain import BOOK, FULL, card, digest, encoded, load, read_grid, records, require, save, screen
from run_energy import make_spans


def bind():
    plan = load(HERE / "protocol.json")
    receipt = load(RECEIPT)
    pin = plan["day_gain_receipt_sha256"]
    require(pin == digest(RECEIPT) and receipt["exact_replay"] and receipt["gitless"]
            and receipt["status"] == receipt["independent_audit"]["status"] == "PASS",
            "pinned verified reference comparison")
    paths = receipt["files_sha256"] | {str(RECEIPT.relative_to(OWNER)): pin}
    for path, want in paths.items():
        src = OWNER / path
        require(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == want,
                "confined verified input")
    _, energy_plan, source, lab, power, sparse, calendar, energy, method = run_day_gain.bind()
    before = PARENT / "results/study.json"
    require(load(run_day_gain.FREEZE) == method and digest(run_day_gain.FREEZE) == receipt["freeze_sha256"]
            and digest(before) == receipt["study_sha256"], "same certified predecessor")
    names = ("README.md", "protocol.json", "run_temperature.py", "audit_temperature.py")
    marker = {"study": plan["study"], "source_sha256": paths,
              "files_sha256": {name: digest(HERE / name) for name in names}}
    return plan, energy_plan, source, lab, power, sparse, calendar, energy, marker


def predictions(grid, reference, row, lo, hi):
    address, stamp, g, t, y = row
    axis = grid.temperatures
    if not axis[0] <= t + lo <= t + hi <= axis[-1]:
        return None
    cuts = {lo, hi, Q(0)} | {k - t for k in axis if lo < k - t < hi}
    gw = dict(weights(grid.irradiance, g))
    if len(gw) == 2:
        for a, b in pairwise(axis):
            blanks = [(x, k) for x, k in product(gw, (a, b)) if grid.cells[x, k][1] is None]
            if len(blanks) == 1:
                x, k = blanks[0]
                other = a + b - k
                crossing = k + (other - k) * gw[x] - t
                if lo < crossing < hi:
                    cuts.add(crossing)
    cuts = sorted(cuts)
    midpoints = [(a + b) / 2 for a, b in pairwise(cuts)]
    queries = cuts + midpoints
    points = [q[-1] for q in screen(((address, stamp, g, t + c, y) for c in queries), grid, reference)]
    if None in points:
        return None
    for (a, b), center in zip(pairwise(points[:len(cuts)]), points[len(cuts):], strict=True):
        require(tuple((x + z) / 2 for x, z in zip(a, b, strict=True)) == center,
                "continuous affine predictions on every supported temperature piece")
    return tuple(tuple(zip(cuts, column, strict=True)) for column in zip(*points[:len(cuts)], strict=True))


def linear_pieces(knots, gain, measured):
    for (a, x), (b, y) in pairwise(knots):
        slope = (y - x) * gain / (b - a)
        yield a, b, slope, x * gain - measured - a * slope


def sum_pieces(terms, lo, hi):
    spans = defaultdict(lambda: [Q(0), Q(0)])
    spans[lo]
    spans[hi]
    for term in terms:
        for a, b, s, c in term:
            spans[a][0] += s
            spans[a][1] += c
            spans[b][0] -= s
            spans[b][1] -= c
    slope = intercept = Q(0)
    for a, b in pairwise(sorted(spans)):
        ds, dc = spans[a]
        slope += ds
        intercept += dc
        yield a, b, slope, intercept


def absolute(term):
    for a, b, s, c in term:
        # A change in sign inside the segment creates one additional breakpoint.
        if (s * a + c) * (s * b + c) < 0:
            root = -c / s
            sign = 1 if s > 0 else -1
            yield a, root, -sign * s, -sign * c
            yield root, b, sign * s, sign * c
        else:
            sign = 1 if s * (a + b) / 2 + c >= 0 else -1
            yield a, b, sign * s, sign * c


def ties(left, right, lo, hi):
    negated = ((a, b, -s, -c) for a, b, s, c in right)
    bands = []
    for a, b, s, c in sum_pieces((left, negated), lo, hi):
        if s:
            r = -c / s
            if not a <= r <= b:
                continue
            a = b = r
        elif c:
            continue
        if bands and bands[-1][1] == a:
            bands[-1][1] = b
        else:
            bands.append([a, b])
    return bands


def score(columns, models, count, checkpoints, lo, hi):
    curves = [list(sum_pieces((absolute(term) for term in terms), lo, hi)) for terms in columns]
    values = {}
    for x in checkpoints:
        mae = {m: next((s * x + c) / count for a, b, s, c in curve if a <= x <= b)
               for m, curve in zip(models, curves, strict=True)}
        values[str(x)] = {"MAE": mae, "leaders": [m for m in models if mae[m] == min(mae.values())]}
    nominal = values["0"]["leaders"]
    zeros, closest = {}, {direction: [] for direction in ("cooler", "warmer")}
    for (m, a), (n, b) in combinations(zip(models, curves, strict=True), 2):
        zeros[f"{m}:{n}"] = intervals = ties(a, b, lo, hi)
        if m not in nominal and n not in nominal:
            continue
        for direction, candidates, choose in (
            ("cooler", [min(v, 0) for u, v in intervals if u <= 0], max),
            ("warmer", [max(u, 0) for u, v in intervals if v >= 0], min),
        ):
            if candidates:
                rivals = ({n} if m in nominal else set()) | ({m} if n in nominal else set())
                closest[direction].extend((choose(candidates), rival) for rival in rivals)
    first = {}
    for direction, rivals in closest.items():
        shift = min((x for x, _ in rivals), key=abs, default=None)
        first[direction] = {"offset_C": shift, "rivals": sorted({m for x, m in rivals if x == shift})}
    return {"checkpoints": values, "pairwise_tie_offsets_C": zeros, "first_nominal_leader_ties": first}


def build(plan, energy_plan, source, lab, power, sparse, calendar, energy, marker):
    lo, hi = map(Q, plan["offset_bounds_C"])
    month = source["score_month"]
    models = source["models"]
    grid = read_grid(BOOK, power["workbook_sheet"], lab["matrix_cells"], lab["published_blank_cells"])
    reference = card(power)
    rows = list(records(OWNER / source["months"][month], month))
    nominal = screen(rows, grid, reference)
    require([[i, role] for i, _, role, _, _ in nominal] == sparse["runs"][month]["ledger"],
            "same nominal source dispositions")
    retained, ledger = [], []
    for (i, stamp, role, y, p), row in zip(nominal, rows, strict=True):
        trace = predictions(grid, reference, row, lo, hi) if p is not None else None
        if trace is not None:
            require(tuple(dict(knots)[0] for knots in trace) == p, "same nominal prediction")
            ledger.append((i, stamp.date().isoformat(), role))
        retained.append((i, stamp, role, y, trace))
    spacing = energy_plan["reading_spacing_s"]
    spans = make_spans(retained, spacing)
    support = {"nominal_rows_by_role": Counter(role for _, _, role, _, p in nominal if p is not None),
               "retained_rows_by_role": Counter(role for _, _, role in ledger),
               "retained_rows_by_date": Counter(day for _, day, _ in ledger),
               "retained_source_rows": [i for i, _, _ in ledger],
               "retained_intervals_by_date": {day: len(edges) for day, edges in spans.items() if edges}}
    result = {}
    for mode in plan["comparisons"]:
        cal = "daily_energy" if mode == "daily_energy_energy_gain" else "point_power"
        gains = [Q(energy["calibration"][cal][FULL]["gains"][m]) for m in models]
        whole = energy["full_calendar"][cal]["energy_scores"]["all"]["mean_daily_absolute_energy_error_Wh"]
        counts = len(support["retained_intervals_by_date"])
        if mode == "instantaneous_point_gain":
            whole = calendar["evaluations"][FULL][FULL]["all"]["MAE_W"]
            counts = len(ledger)
            columns = [[linear_pieces(trace[j], gain, y) for _, _, _, y, trace in retained if trace is not None]
                       for j, gain in enumerate(gains)]
        else:
            columns = []
            for j, gain in enumerate(gains):
                days = []
                for edges in spans.values():
                    if edges:
                        pieces = [linear_pieces(p[j], gain * h / 2, y * h / 2)
                                  for _, h, x, z, a, b in edges for p, y in ((a, x), (b, z))]
                        days.append(sum_pieces(pieces, lo, hi))
                columns.append(days)
        result[mode] = score(columns, models, counts, plan["report_offsets_C"], lo, hi) | {"nominal_full_roster_MAE": whole}
    return marker | {"models": models, "support": support, "comparisons": result}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh temperature study")
        save(FREEZE, method)
        print(digest(FREEZE))
        return
    require(digest(FREEZE) == args.freeze_sha256 and load(FREEZE) == method, "pinned temperature method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        save(first, marker)
        save(study, build(*inputs, marker))
        print(digest(study))
        return
    require(load(first) == marker and digest(study) == args.study_sha256, "pinned temperature outcome")
    if args.action == "replay":
        require(study.read_bytes() == encoded(build(*inputs, marker)), "byte-identical temperature replay")
        print(args.study_sha256)
    else:
        from audit_temperature import audit
        proof = audit(*inputs, load(study), marker)
        sys.stdout.buffer.write(encoded(proof | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
