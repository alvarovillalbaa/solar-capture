"""Exact positive-scale feasibility for one-parameter irradiance families."""

from fractions import Fraction as Q
from itertools import product


def graph_closure(powers, error, continuity):
    n = 2*len(powers)
    distance = [[None]*n for _ in range(n)]
    for node in range(n):
        distance[node][node] = Q(1)
    for i, (p, q) in enumerate(powers):
        left, right = 2*i, 2*i+1
        distance[left][right] = (q+error)/(p-error)
        distance[right][left] = (p+error)/(q-error)
        if i:
            for j in (left, right):
                distance[j-2][j] = 1+continuity
                distance[j][j-2] = 1/(1-continuity)
    for k in range(n):
        for i in range(n):
            if distance[i][k] is None:
                continue
            for j in range(n):
                if distance[k][j] is not None:
                    value = distance[i][k]*distance[k][j]
                    if distance[i][j] is None or value < distance[i][j]:
                        distance[i][j] = value
    return None if any(distance[j][j] < 1 for j in range(n)) else distance


def temperature_boxes(temperatures, coefficients, width):
    boxes = []
    for t in temperatures:
        values = [1+gamma*(t+shift-25) for gamma, shift in product(coefficients, (-width, width))]
        if min(values) <= 0:
            raise ValueError("nonpositive temperature factor")
        boxes.append((min(values), max(values)))
    return boxes


def affine_light_boxes(lights, mode, origin, noise):
    if mode == "samplewise_halfwidth":
        return [((-Q(1), g), (Q(1), g)) for g in lights], (Q(1), Q(0), ["nonnegative_halfwidth"])
    shape, unit = mode.split("_")
    boxes = []
    for j, g in enumerate(lights):
        applies = (j == origin) if shape == "pulse" else (j >= origin)
        slope = (g if unit == "relative" else Q(1)) if applies else Q(0)
        boxes.append(((slope, g-noise), (slope, g+noise)))
    domain = (Q(1), Q(1), ["nonnegative_center_multiplier"]) if unit == "relative" else None
    return boxes, domain


def slack_constraints(boxes, temperatures, power, distance, error, floor, domain):
    if domain is not None:
        yield domain
    for k, (_, (m, b)) in enumerate(boxes):
        yield m, b-floor, ["positive_light_support", k]
    for i, start in enumerate(power):
        lower, _ = boxes[i//2]
        for j, finish in enumerate(power):
            _, upper = boxes[j//2]
            positive = distance[i][j]*(start+error)*temperatures[j//2][1]
            negative = (finish-error)*temperatures[i//2][0]
            for source, part in (("linear_lower", lower), ("irradiance_floor", (Q(0), floor))):
                yield (positive*upper[0]-negative*part[0], positive*upper[1]-negative*part[1],
                       [source, i, j])


def interval_from_slacks(slacks):
    lower = upper = obstruction = None
    lower_label = upper_label = None
    for a, b, label in slacks:
        if a > 0 and (lower is None or -b/a > lower):
            lower, lower_label = -b/a, label
        elif a < 0 and (upper is None or -b/a < upper):
            upper, upper_label = -b/a, label
        elif a == 0 and b < 0 and obstruction is None:
            obstruction = label
    compatible = obstruction is None and (lower is None or upper is None or lower <= upper)
    return {"interval": [lower, upper] if compatible else None,
            "tight_lower": [lower, lower_label] if lower is not None else None,
            "tight_upper": [upper, upper_label] if upper is not None else None,
            "constant_refusal": obstruction}


def point_in(interval, value):
    return interval is not None and (interval[0] is None or interval[0] <= value) and (interval[1] is None or value <= interval[1])


def common_range(intervals):
    if any(box is None for box in intervals):
        return None
    lower = max((b[0] for b in intervals if b[0] is not None), default=None)
    upper = min((b[1] for b in intervals if b[1] is not None), default=None)
    return None if lower is not None and upper is not None and lower > upper else [lower, upper]


def best_coverage(intervals):
    candidates = {Q(0), *(x for box in intervals if box is not None for x in box if x is not None)}
    best = min(candidates, key=lambda x: (-sum(point_in(box, x) for box in intervals), abs(x), x))
    return best, [i for i, box in enumerate(intervals) if point_in(box, best)]


def assignment(parameter, boxes, temperatures, powers, graph, dp, floor):
    light = [(max(floor, low[0]*parameter+low[1]), high[0]*parameter+high[1]) for low, high in boxes]
    bounds = [(glo*flo, ghi*fhi) for (glo, ghi), (flo, fhi) in zip(light, temperatures, strict=True)]
    upper_scale = [(p+dp)/bounds[i//2][0] for i, p in enumerate(powers)]
    scale = [min(graph[i][j]*u for i, u in enumerate(upper_scale)) for j in range(len(powers))]
    result = []
    for k, ((glo, ghi), (flo, fhi)) in enumerate(zip(light, temperatures, strict=True)):
        cells = list(zip(powers[2*k:2*k+2], scale[2*k:2*k+2], strict=True))
        denominator = max(glo*flo, *((observed-dp)/s for observed, s in cells))
        if denominator > min(ghi*fhi, *((observed+dp)/s for observed, s in cells)):
            raise ValueError("no shared irradiance-temperature factor")
        factor = max(flo, denominator/ghi)
        result.append({"irradiance_W_m2": denominator/factor, "thermal_factor": factor,
                       "powers_W": [s*denominator for _, s in cells], "scales": [s for _, s in cells]})
    return result
