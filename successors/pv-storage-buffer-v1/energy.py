"""Exact sampled- and ramp-bounded energy and ideal stock requirements."""

from fractions import Fraction as Q
from itertools import accumulate

from observations import require


def trapezoid(left, right, seconds):
    return (left + right) * Q(seconds, 7200)


def bounds(left, right, seconds, rate):
    left, right, rate = map(Q, (left, right, rate))
    require(min(left, right, rate) >= 0 and seconds > 0 and abs(left - right) <= seconds * rate,
            "compatible nonnegative ramp endpoints")
    linear = trapezoid(left, right, seconds)
    if rate == 0:
        return linear, linear
    delta = (rate * seconds) ** 2 - (right - left) ** 2
    wedge = delta / (rate * 14400)
    trough = min(Q(0), (left + right - rate * seconds) / 2)
    return linear - wedge + trough**2 / (rate * 3600), linear + wedge


def prefix_buffer(plan, lower, upper):
    """Minimum common initial stock and capacity for every admissible prefix."""
    lows = list(accumulate((a - b for a, b in zip(lower, plan, strict=True)), initial=Q(0)))
    highs = list(accumulate((a - b for a, b in zip(upper, plan, strict=True)), initial=Q(0)))
    low, high = min(lows), max(highs)
    return {"capacity_Wh": high - low, "initial_Wh": -low,
            "lower_binding_knot": lows.index(low), "upper_binding_knot": highs.index(high),
            "terminal_stock_limits_Wh": [lows[-1] - low, highs[-1] - low]}


def envelopes(group, seconds, floor, factors):
    base = [trapezoid(link.left, link.right, seconds) for link in group]
    speed = max(floor, max(abs(link.right - link.left) / seconds for link in group))
    paths = {"linear": (base, base)}
    for factor in factors:
        intervals = [bounds(link.left, link.right, seconds, speed * factor) for link in group]
        paths[f"ramp_{factor}x"] = tuple(zip(*intervals, strict=True))
    return speed, paths
