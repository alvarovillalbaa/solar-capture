"""Project two transfers sharing one source coefficient onto two clock biases."""

from itertools import pairwise


def clip(left, right, slope, intercept):
    """Intersect a closed interval with slope*x + intercept <= 0."""
    if slope > 0:
        right = min(right, -intercept / slope)
    elif slope < 0:
        left = max(left, -intercept / slope)
    elif intercept > 0:
        return None
    return (left, right) if left <= right else None


def linked_minimum(domain, rate, source, controlling, other, controlling_max):
    """Return the minimum required second correction and an attaining source gamma.

    Each receiver is (steps, cool_delta, raw_light_plus_residual, scaled_source_light).
    The scaled source light includes the transfer's positive electrical ratio.
    """
    lo, hi = domain
    if lo >= hi or rate < 0:
        raise ValueError("requires a positive domain width and nonnegative cap")
    distance, cool, light, scale = controlling
    distance2, cool2, light2, scale2 = other
    start, split2 = max(lo, hi - distance * rate), max(lo, hi - distance2 * rate)
    ceiling = light + controlling_max
    if not (0 < source and 0 < cool and 0 < cool2 and 0 < scale and 0 < scale2 and 0 < ceiling
            and min(1 + lo * t for t in (source, cool, cool2)) > 0):
        raise ValueError("requires positive linked transfer support")
    solutions = []
    points = sorted({lo, start, split2, hi})
    for left, right in pairwise(points):
        intercept, slope = (1 + cool * distance * rate, cool) if right <= start else (1 + cool * hi, 0)
        feasible = clip(left, right, scale * source - ceiling * slope, scale - ceiling * intercept)
        if feasible:
            for g in feasible:
                factor = 1 + cool2 * min(hi, g + distance2 * rate)
                solutions.append((scale2 * (1 + source * g) / factor - light2, g))
    return min(solutions) if solutions else None


def path_fits(record, bias, target, floor, path):
    light, warm, cool, ratios = record
    lower = [max(floor, a + b - target) for a, b in zip(light, bias, strict=True)]
    upper = [a + b + target for a, b in zip(light, bias, strict=True)]
    if any(a > b for a, b in zip(lower, upper, strict=True)):
        return False
    start = [g * (1 + t * w) for g, t, w in zip(lower, path, warm, strict=True)]
    end = [g * (1 + t * c) for g, t, c in zip(upper, path, cool, strict=True)]
    return all(ratio * start[i // 2] <= end[j // 2]
               for i, row in enumerate(ratios) for j, ratio in enumerate(row))
