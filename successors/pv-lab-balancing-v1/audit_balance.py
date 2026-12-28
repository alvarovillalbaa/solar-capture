"""Reopen the source readings and independently check the continuous stock proofs."""

from collections import defaultdict
from fractions import Fraction as Q
from itertools import groupby, pairwise
from math import ceil, floor

from audit_energy import timestamps
from independent_tri import matrix, samples
from run_energy import BOOK, FULL, OWNER, encoded, require


def same(a, b, message):
    require(encoded(a) == encoded(b), message)


def cleared_groups(path, grid, month, step, ledger):
    pairs = list(zip(timestamps(path, month), samples(path, grid, month), strict=True))
    points = []
    for (row, day, tick), (idx, date, power, support, values) in pairs:
        require(row == idx and int(day[-2:]) == date, "same source reading and clock")
        points.append((row, day, tick, support, power, values))
    same([[p[0], p[3]] for p in points], ledger, "same per-row support decisions")
    valid = [i for i, (a, b) in enumerate(pairwise(points))
             if a[5] is not None and b[5] is not None and a[1] == b[1]
             and a[0] + 1 == b[0] and a[2] + step == b[2]]
    for _, run in groupby(enumerate(valid), lambda item: item[1] - item[0]):
        idx = [i for _, i in run]
        yield points[idx[0]:idx[-1] + 2]


def label(date, tick):
    hours, seconds = divmod(tick, 3600)
    minutes, seconds = divmod(seconds, 60)
    return f"{date}T{hours:02d}:{minutes:02d}:{seconds:02d}"


def segments(reference, actual, spacing, profile):
    residual = [y - x for x, y in zip(reference, actual, strict=True)]
    hours = Q(spacing, 3600)
    net = sum((x + y) * hours / 2 for x, y in pairwise(residual))
    bias = net / (hours * (len(residual) - 1)) if profile["reference_shift"] == "block_mean" else Q(0)
    corrected = [v - bias for v in residual]
    ce, de = Q(profile["charge_efficiency"]), Q(profile["discharge_efficiency"])
    knot_values = [(Q(0), Q(0))]
    turns = []
    buy = sell = Q(0)
    between = 0
    for i, (a, b) in enumerate(pairwise(corrected)):
        integral = (a + b) * hours / 2
        if a * b < 0:
            t = -a * spacing / (b - a)
            triangle = a * a * hours / (2 * abs(b - a))
            if a > 0:
                turns.append((ce * (buy + triangle) - sell / de, i * spacing + t))
                buy += triangle
                sell += triangle - integral
            else:
                turns.append((ce * buy - (sell + triangle) / de, i * spacing + t))
                sell += triangle
                buy += integral + triangle
            between += 1
        else:
            buy += max(integral, 0)
            sell += max(-integral, 0)
        knot_values.append((ce * buy - sell / de, Q((i + 1) * spacing)))
    best = min(v for v, _ in knot_values + turns)
    peak = max(v for v, _ in knot_values + turns)
    start = min(t for v, t in knot_values + turns if v == best)
    stop = min(t for v, t in knot_values + turns if v == peak)
    end = ce * buy - sell / de
    require(buy - sell == net - bias * (len(residual) - 1) * hours, "DC residual energy closes independently")
    if profile["reference_shift"] == "block_mean":
        require(buy == sell, "energy-matched reference has equal charge and discharge at the DC port")
    return {"reference_shift_W": bias, "minimum_reference_W": min(reference) + bias,
            "charged_DC_Wh": buy, "discharged_DC_Wh": sell, "terminal_stock_change_Wh": end,
            "minimum_stock_change": {"Wh": best, "seconds_from_start": start},
            "maximum_stock_change": {"Wh": peak, "seconds_from_start": stop},
            "minimum_capacity_Wh": peak - best, "knot_only_capacity_Wh": max(knot_values)[0] - min(knot_values)[0],
            "initial_stock_Wh": -best, "charge_rating_W": max(0, *corrected),
            "discharge_rating_W": -min(0, *corrected), "exact_cycle": end == 0}, between


def check_rollup(report, records, scale):
    low = min(Q(row["minimum_stock_change"]["Wh"]) for row in records)
    high = max(Q(row["maximum_stock_change"]["Wh"]) for row in records)
    require(Q(report["common_initial_stock_Wh"]) == -low and Q(report["common_capacity_Wh"]) == high - low,
            "exact fleet capacity and common opening")
    require(Q(report["minimum_reference_W"]) == min(Q(row["minimum_reference_W"]) for row in records),
            "minimum reference across all blocks")
    for key in ("minimum_capacity_Wh", "charge_rating_W", "discharge_rating_W"):
        xs = [Q(row[key]) for row in records]
        peak = max(xs)
        witness = report["worst_block"][key]
        require(Q(witness["value"]) == peak and witness["block_index"] == xs.index(peak), "maximum and source block")
    missed = [Q(row["minimum_capacity_Wh"]) - Q(row["knot_only_capacity_Wh"]) for row in records]
    require(min(missed) >= 0 and report["blocks_with_interior_capacity_gain"] == sum(v > 0 for v in missed)
            and Q(report["largest_missed_capacity_Wh"]) == max(missed)
            and report["largest_missed_capacity_block_index"] == missed.index(max(missed)), "all missed stock excursions")
    endings = [Q(row["terminal_stock_change_Wh"]) for row in records]
    require(report["exact_cycles"] == endings.count(0), "complete count of exact cycles")
    limits = [Q(sum(rounding(v * scale) for v in endings), scale) for rounding in (floor, ceil)]
    same(report["total_terminal_stock_change_Wh_bounds"], limits, "outward-rounded summed terminal drift")


def audit(plan, parent, source, lab, power, sparse, previous, saved, marker):
    month = source["score_month"]
    lattice = parent["reading_spacing_s"]
    require(all(saved[k] == v for k, v in marker.items()) and saved["evaluation_month"] == month
            and saved["link_spacing_s"] == lattice, "registered months and time spacing")
    grid = matrix(BOOK, lab, power)
    path = OWNER / source["months"][month]
    groups = list(cleared_groups(path, grid, month, lattice, sparse["runs"][month]["ledger"]))
    spans = 0
    daily = defaultdict(lambda: [0, Q(0)])
    modes, models = parent["calibration_modes"], source["models"]
    scenarios = plan["scenarios"]
    reconciled = {mode: {m: defaultdict(Q) for m in models} for mode in modes}
    checked = sign_changes = 0
    for i, (group, metadata) in enumerate(zip(groups, saved["blocks"], strict=True)):
        first, last = group[0], group[-1]
        day = first[1]
        steps = len(group) - 1
        same(metadata, {"first_row": first[0], "last_row": last[0], "spans": steps,
                        "start": label(day, first[2]), "end": label(day, last[2])}, "maximal original contiguous block")
        spans += steps
        measured = [node[4] for node in group]
        daily[day][0] += steps
        daily[day][1] += sum((a + b) * Q(lattice, 7200) for a, b in pairwise(measured))
        for mode, cards in saved["results"].items():
            require(set(cards) == set(models), "all three registered reference maps")
            gains = previous["calibration"][mode][FULL]["gains"]
            for idx, m in enumerate(models):
                targets = [Q(gains[m]) * p[5][idx] for p in group]
                for case, profile in scenarios.items():
                    result = cards[m][case][i]
                    want, roots = segments(targets, measured, lattice, profile)
                    same(result, want, "exact block endpoints, interior stock extrema and port energy")
                    require(want["minimum_reference_W"] >= 0, "nonnegative DC reference")
                    if case == "raw_ideal":
                        reconciled[mode][m][day] -= want["terminal_stock_change_Wh"]
                    checked += 1
                    sign_changes += roots
    for records in (saved["results"], saved["summaries"]):
        require(set(records) == set(modes), "both full-calendar July calibrations")
    for mode in modes:
        before = previous["full_calendar"][mode]["per_date"]["all"]
        require(set(before) == set(daily), "same evaluation calendar and support")
        for d, (n, observed) in daily.items():
            require(before[d]["spans"] == n and Q(before[d]["observed_Wh"]) == observed, "measured energy conservation")
            same({m: reconciled[mode][m][d] for m in models}, before[d]["signed_error_Wh"], "raw residual ties to daily ledger")
        require(set(saved["summaries"][mode]) == set(models), "summary covers all models")
        for m in models:
            require(set(saved["results"][mode][m]) == set(saved["summaries"][mode][m]) == set(scenarios),
                    "summary covers all storage scenarios")
            for case in scenarios:
                rows = saved["results"][mode][m][case]
                require(len(rows) == len(groups), "no omitted or duplicate block results")
                check_rollup(saved["summaries"][mode][m][case], rows, plan["total_drift_units_per_Wh"])
    return {"status": "PASS", "source_rows_checked": len(sparse["runs"][month]["ledger"]),
            "spans_checked": spans, "blocks_checked": len(groups), "block_scenarios_checked": checked,
            "interior_turning_points_checked": sign_changes, "daily_residual_reconciliations": len(daily) * len(modes) * len(models)}
