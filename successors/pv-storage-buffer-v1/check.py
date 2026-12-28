"""Reintegrate ramp polygons and check both extremal state trajectories."""

from fractions import Fraction as Q
from itertools import combinations

from observations import require


def polygon_energy(left, right, seconds, rate, upper):
    if upper:
        lines = ((left, rate), (right + rate * seconds, -rate))
        select = min
    else:
        lines = ((left, -rate), (right - rate * seconds, rate), (Q(0), Q(0)))
        select = max
    times = {Q(0), Q(seconds)}
    for (intercept, slope), (other, speed) in combinations(lines, 2):
        if slope == speed:
            continue
        crossing = (other - intercept) / (slope - speed)
        if 0 < crossing < seconds:
            times.add(crossing)
    points = [(t, select(a + b * t for a, b in lines)) for t in sorted(times)]
    require(points[0][1] == left and points[-1][1] == right and
            all(p >= 0 for _, p in points), "same nonnegative endpoint path")
    return sum((t1 - t0) * (p0 + p1) for (t0, p0), (t1, p1) in zip(points, points[1:])) / 7200


def verify_energies(group, seconds, speed, factors, paths):
    for i, row in enumerate(group):
        observed = (row.left + (row.right - row.left) / 2) * seconds / 3600
        require(paths["linear"][0][i] == paths["linear"][1][i] == observed, "independent linear energy")
        for factor in factors:
            lo, hi = (path[i] for path in paths[f"ramp_{factor}x"])
            require(0 <= lo <= observed <= hi, "sample-linear path in modeled uncertainty")
            require(lo == polygon_energy(row.left, row.right, seconds, speed * factor, upper=False)
                    and hi == polygon_energy(row.left, row.right, seconds, speed * factor, upper=True),
                    "exact affine-envelope integral")


def verify_buffer(schedule, paths, result):
    initial = result["initial_Wh"]
    capacity = result["capacity_Wh"]
    low, high = initial, initial
    seen_min, seen_max = low, high
    first_low = first_high = 0
    for knot, (planned, available_low, available_high) in enumerate(
            zip(schedule, *paths, strict=True), 1):
        low += available_low - planned
        high += available_high - planned
        require(0 <= low <= high <= capacity, "both extreme paths stay inside the common stock limits")
        if low < seen_min:
            seen_min, first_low = low, knot
        if high > seen_max:
            seen_max, first_high = high, knot
    require(0 <= initial <= capacity and seen_min == 0 and seen_max == capacity
            and first_low == result["lower_binding_knot"] and first_high == result["upper_binding_knot"]
            and result["terminal_stock_limits_Wh"] == [low, high], "attained stock certificate")
