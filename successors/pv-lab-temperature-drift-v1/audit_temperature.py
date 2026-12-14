"""Rebuild temperature support and exact ties from raw readings and slope jumps."""

from collections import Counter, defaultdict
import csv
from datetime import datetime
from fractions import Fraction as Q
from itertools import combinations, pairwise

from independent_tri import forecast, matrix, need
from run_temperature import BOOK, OWNER


def samples(path, grid, lo, hi):
    _, gs, ts, _, _ = grid
    with path.open(newline="", encoding="ascii") as file:
        reader = csv.reader(file, delimiter=";")
        header = [entry.strip() for entry in next(reader)]
        date, time, p, ir, temp = map(header.index, ("Date", "Time", "Pm", "Gpoa", "Tbom"))
        for i, raw in enumerate(reader, 2):
            stamp = datetime.fromisoformat("-".join(reversed(raw[date].split("."))) + "T" + raw[time])
            y, g, t = (None if raw[k].strip().lower() in {"", "na", "nan"} else Q(raw[k]) for k in (p, ir, temp))
            yield i, stamp, y, *slice_maps(grid, gs, ts, y, g, t, lo, hi)


def slice_maps(grid, gs, ts, y, g, t, lo, hi):
    if None in (y, g, t) or y < 0 or not gs[0] <= g <= gs[-1] or not ts[0] <= t <= ts[-1]:
        return None, None, None
    role, base = forecast(grid, g, t)
    if base is None or t + lo < ts[0] or t + hi > ts[-1]:
        return role, base, None

    # Intersect the vertical line with both diagonals in each cell. This is a
    # superset of every possible edge where a sparse triangle can begin or end.
    levels = set(ts)
    for left, right in pairwise(gs):
        if left < g < right:
            f = (g - left) / (right - left)
            for a, b in pairwise(ts):
                levels.update((a + f * (b - a), b - f * (b - a)))
    cuts = sorted({lo, hi} | {k - t for k in levels if lo < k - t < hi})
    values = [forecast(grid, g, t + x)[1] for x in cuts]
    if None in values:
        return role, base, None
    for (a, b), (u, v) in zip(pairwise(cuts), pairwise(values), strict=True):
        for f in (Q(1, 3), Q(2, 3)):
            _, w = forecast(grid, g, t + (1 - f) * a + f * b)
            if w is None:
                return role, base, None
            need(w == [(1 - f) * x + f * z for x, z in zip(u, v, strict=True)],
                 "independent affine interior forecasts")
    return role, base, list(zip(cuts, values, strict=True))


class Hinges:
    def __init__(self):
        self.value = Q(0)
        self.slope = Q(0)
        self.jumps = defaultdict(Q)

    def add(self, points, weight):
        self.value += points[0][1] * weight
        previous = Q(0)
        for j, ((a, u), (b, v)) in enumerate(pairwise(points)):
            slope = (v - u) / (b - a) * weight
            if j:
                self.jumps[a] += slope - previous
            else:
                self.slope += slope
            previous = slope

    def points(self, lo, hi):
        value, x, slope = self.value, lo, self.slope
        yield x, value
        for z, jump in sorted(self.jumps.items()):
            if jump:
                value += (z - x) * slope
                yield z, value
                x, slope = z, slope + jump
        yield hi, value + (hi - x) * slope


def crossing(a, u, b, v):
    return (a * abs(v) + b * abs(u)) / (abs(v) + abs(u))


def absolute_points(points):
    knots = [points[0]]
    for (a, u), (b, v) in pairwise(points):
        if u * v < 0:
            knots.append((crossing(a, u, b, v), Q(0)))
        knots.append((b, abs(v)))
    knots[0] = (points[0][0], abs(points[0][1]))
    return knots


def zero_sets(points):
    bands = []
    for (a, u), (b, v) in pairwise(points):
        if u == v == 0:
            region = [a, b]
        elif not u:
            region = [a, a]
        elif not v:
            region = [b, b]
        elif u * v < 0:
            x = crossing(a, u, b, v)
            region = [x, x]
        else:
            continue
        if bands and bands[-1][1] == region[0]:
            bands[-1][1] = region[1]
        else:
            bands.append(region)
    return bands


def value_at(points, x):
    a, u, b, v = next((a, u, b, v) for (a, u), (b, v) in pairwise(points) if a <= x <= b)
    return ((b - x) * u + (x - a) * v) / (b - a)


def interval_weights(rows, spacing, column):
    days = defaultdict(Counter)
    intervals = Counter()
    for a, b in pairwise(rows):
        i, left, _, *_ = a
        j, right, _, *_ = b
        if j == i + 1 and left.date() == right.date() and (right - left).total_seconds() == spacing:
            if a[column] is not None and b[column] is not None:
                day = left.date().isoformat()
                intervals[day] += 1
                days[day].update((i, j))
    return days, intervals


def audit(plan, energy_plan, source, lab, power, sparse, calendar, energy, saved, marker):
    lo, hi = map(Q, plan["offset_bounds_C"])
    month = source["score_month"]
    models = source["models"]
    grid = matrix(BOOK, lab, power)
    rows = list(samples(OWNER / source["months"][month], grid, lo, hi))
    lookup = {row[0]: row for row in rows}
    nominal = [i for i, _, _, _, base, _ in rows if base is not None]
    retained = [i for i, _, _, _, _, support in rows if support is not None]
    spacing = energy_plan["reading_spacing_s"]
    stable_days, intervals = interval_weights(rows, spacing, 5)
    full_days, _ = interval_weights(rows, spacing, 4)
    ledger = {"nominal_rows_by_role": Counter(lookup[i][3] for i in nominal),
              "retained_rows_by_role": Counter(lookup[i][3] for i in retained),
              "retained_rows_by_date": Counter(lookup[i][1].date().isoformat() for i in retained),
              "retained_source_rows": retained,
              "retained_intervals_by_date": intervals}
    need(all(saved[k] == v for k, v in marker.items()) and saved["support"] == ledger
         and saved["models"] == models and set(saved["comparisons"]) == set(plan["comparisons"]),
         "independent support and stable cohort")
    slopes = intersections = 0
    for mode, claim in saved["comparisons"].items():
        instantaneous = mode == "instantaneous_point_gain"
        calibration = "daily_energy" if mode == "daily_energy_energy_gain" else "point_power"
        gains = energy["calibration"][calibration]["full"]["gains"]
        total = len(retained) if instantaneous else len(stable_days)
        curves = {}
        for j, m in enumerate(models):
            gain = Q(gains[m])
            raw = {i: [gain * p[j] - y, [(x, gain * v[j] - y) for x, v in support] if support else None]
                   for i, _, y, _, p, support in rows if p is not None}
            mean = Hinges()
            if instantaneous:
                reference = sum(abs(raw[i][0]) for i in nominal) / len(nominal)
                for i in retained:
                    mean.add(absolute_points(raw[i][1]), Q(1, total))
            else:
                h = Q(spacing, 7200)
                reference = h * sum(abs(sum(raw[i][0] * n for i, n in terms.items()))
                                    for terms in full_days.values()) / len(full_days)
                for terms in stable_days.values():
                    aggregate = Hinges()
                    for i, n in terms.items():
                        aggregate.add(raw[i][1], n * h)
                    mean.add(absolute_points(list(aggregate.points(lo, hi))), Q(1, total))
            need(reference == Q(claim["nominal_full_roster_MAE"][m]), "independent full nominal reference")
            curves[m] = list(mean.points(lo, hi))
            slopes += len(curves[m]) - 1

        for x in plan["report_offsets_C"]:
            mae = {m: value_at(curves[m], x) for m in models}
            submitted = claim["checkpoints"][str(x)]
            need(mae == {m: Q(v) for m, v in submitted["MAE"].items()}
                 and submitted["leaders"] == [m for m in models if mae[m] == min(mae.values())],
                 "independent score checkpoint and leader")

        nominal_leaders = claim["checkpoints"]["0"]["leaders"]
        directional = {"cooler": [], "warmer": []}
        for a, b in combinations(models, 2):
            difference = Hinges()
            difference.add(curves[a], 1)
            difference.add(curves[b], -1)
            bands = zero_sets(difference.points(lo, hi))
            need(bands == [list(map(Q, pair)) for pair in claim["pairwise_tie_offsets_C"][f"{a}:{b}"]],
                 "independent complete pairwise temperature ties")
            intersections += len(bands)
            for leader, rival in ((a, b), (b, a)):
                if leader in nominal_leaders:
                    directional["cooler"].extend((min(v, 0), rival) for u, v in bands if u <= 0)
                    directional["warmer"].extend((max(u, 0), rival) for u, v in bands if v >= 0)
        for d, roots in directional.items():
            shift = min((x for x, _ in roots), key=abs, default=None)
            result = claim["first_nominal_leader_ties"][d]
            need((None if result["offset_C"] is None else Q(result["offset_C"])) == shift
                 and result["rivals"] == sorted({m for x, m in roots if x == shift}),
                 "independent nearest ties by direction")
    return {"status": "PASS", "original_readings": len(rows), "retained_rows": len(retained),
            "retained_intervals": sum(intervals.values()), "affine_loss_segments": slopes,
            "pairwise_tie_components": intersections}
