"""A pair exclusion and local exact minimization of coefficient drift."""

from fractions import Fraction as Q
from itertools import pairwise

from drift import lower_ratio
from linear import cut_solve, scalar


def edge(record, i, j, domain, rate):
    light, warm, cool, ratios = record
    u, v = i // 2, j // 2
    a = lower_ratio(ratios[i][j], warm[u], cool[v], *domain, abs(u - v) * rate)
    return a, light[u], light[v]


def pair_margins(outbound, returning, cap, target):
    a, x, y = outbound
    b, z, w = returning
    return [b * (a * (x + c - target) - y + z - 2 * target) - w - c - target for c in (-cap, cap)]


def minimum_path(record, domain, bias, target, floor, seed, rounds):
    light, warm, cool, ratios = record
    lower, upper = domain
    n = len(light)
    size = 2 * n + 1
    prior = max(abs(a - b) for a, b in pairwise(seed))
    capacities = [upper - g for g in seed] + [g - lower for g in seed] + [prior]
    box = [(f"bound/{i}", [Q(i == j) for j in range(size)], value) for i, value in enumerate(capacities)]
    allowed = [(max(floor, g + b - target), g + b + target) for g, b in zip(light, bias, strict=True)]
    if any(a > b for a, b in allowed):
        raise ValueError("Seed light support does not meet its floor")
    rows = []
    for i, transfers in enumerate(ratios):
        for j, rate in enumerate(transfers):
            u, v = i // 2, j // 2
            a, b = rate * allowed[u][0], allowed[v][1]
            vector = [Q(0)] * n
            vector[u] += a * warm[u]
            vector[v] -= b * cool[v]
            rhs = b - a - scalar(vector, seed)
            rows.append((f"pair/{i}/{j}", [*vector, *(-x for x in vector), Q(0)], rhs))
    for u, v in pairwise(range(n)):
        for i, j in ((u, v), (v, u)):
            vector = [Q(0)] * n
            vector[i], vector[j] = Q(1), Q(-1)
            rows.append((f"step/{i}/{j}", [*vector, *(-x for x in vector), Q(1)], prior - (seed[i] - seed[j])))
    objective = [Q(0)] * (size - 1) + [Q(1)]
    x, dual, _ = cut_solve(box, rows, objective, rounds)
    lookup = {key: (coef, rhs) for key, coef, rhs in box + rows}
    if any(v < 0 for v in x) or any(scalar(coef, x) > rhs for coef, rhs in lookup.values()):
        raise ValueError("Local drift optimum violates the original inequalities")
    if (any(v <= 0 for v in dual.values())
            or sum(lookup[key][1] * v for key, v in dual.items()) != x[-1]
            or any(sum(lookup[key][0][i] * v for key, v in dual.items()) < c for i, c in enumerate(objective))):
        raise ValueError("Missing exact dual for the local drift minimum")
    path = [g + a - b for g, a, b in zip(seed, x[:n], x[n:2 * n], strict=True)]
    if max(abs(a - b) for a, b in pairwise(path)) != prior - x[-1]:
        raise ValueError("Local minimum is not attained by the saved path")
    return path
