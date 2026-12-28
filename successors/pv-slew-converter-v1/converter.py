"""Exact converter power and a finite storage schedule on a clipped trace."""

from fractions import Fraction as Q


def threshold(values, target):
    """Least nonnegative b with sum(max(0, x-b)) at most target."""
    if sum(values) <= target:
        return Q(0)
    if target == 0:
        return Q(max(values))
    total = count = 0
    for value in sorted(values, reverse=True):
        if total - target >= count * value:
            break
        total += value
        count += 1
    return Q(total-target, count)


def solve(availability, minorant, majorant, cap, width):
    total = sum(availability)
    thresholds = {
        "pointwise": Q(max(p-q for p, q in zip(majorant, minorant, strict=True)), 2),
        "lower_energy": threshold(majorant, total),
        "upper_energy": threshold([cap-q for q in minorant], len(availability)*cap-total),
    }
    power = max(thresholds.values())
    b, scale = power.numerator, power.denominator
    lower = [max(0, p*scale-b) for p in majorant]
    upper = [min(cap*scale, q*scale+b) for q in minorant]
    bottom, top = sum(lower), sum(upper)
    weight = Q(total*scale-bottom, top-bottom) if top > bottom else Q(0)
    w, denominator = weight.numerator, weight.denominator
    net = low = high = 0
    shortage = surplus = forced = 0
    for obs, l, u in zip(availability, lower, upper, strict=True):
        stored = obs*scale
        shortage = max(0, shortage+l-stored)
        surplus = max(0, surplus+stored-u)
        forced = max(forced, shortage, surplus)
        net += (stored-l)*denominator - (u-l)*w
        low, high = min(low, net), max(high, net)
    if net or not 0 <= weight <= 1:
        raise ValueError("cyclic export total and interpolation feasibility")
    energy = 360000*scale
    return {
        "converter_W": power/(width*1000),
        "lower_cuts_W": {key: value/(width*1000) for key, value in thresholds.items()},
        "weight_on_upper": weight,
        "relative_stock_Wh": [Q(low, energy*denominator), Q(high, energy*denominator)],
        "capacity_lower_Wh_at_run_power": Q(forced, energy),
    }
