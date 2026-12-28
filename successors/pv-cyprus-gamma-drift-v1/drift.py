"""Necessary thermal transfer bounds and exact coefficient paths."""

from fractions import Fraction as Q
from itertools import pairwise

from linear import cut_solve


def lower_ratio(scale, warm, cool, low, high, movement):
    if cool >= 0:
        corner = max(low, high - movement)
        candidates = [(c, min(high, c + movement)) for c in (low, corner, high)]
    else:
        corner = min(high, low + movement)
        candidates = [(c, max(low, c - movement)) for c in (low, corner, high)]
    return scale * min((1 + warm * a) / (1 + cool * b) for a, b in candidates)


def relaxation(name, episode, domain, drift, floor):
    light, warm, cool, ratios = episode
    lo, hi = domain
    lines = [(f"{name}/support/{j}", ((j, Q(-1)),), Q(-1), g - floor) for j, g in enumerate(light)]
    for i, row in enumerate(ratios):
        for j, base in enumerate(row):
            u, v = i // 2, j // 2
            a = lower_ratio(base, warm[u], cool[v], lo, hi, abs(u - v) * drift)
            name_part = f"{name}/pair/{i}/{j}"
            lines.extend(((name_part + "/linear", ((u, a), (v, Q(-1))), -(1 + a), light[v] - a * light[u]),
                          (name_part + "/floor", ((v, Q(-1)),), Q(-1), light[v] - a * floor)))
    return lines


def coefficient_path(episode, domain, drift, bias, target, floor, rounds):
    light, warm, cool, ratios = episode
    start, top = domain
    bounds = [(max(floor, g + b - target), g + b + target) for g, b in zip(light, bias, strict=True)]
    if any(a > b for a, b in bounds):
        return None
    n = len(light)
    links = []
    for i, row in enumerate(ratios):
        for j, scale in enumerate(row):
            u, v = i // 2, j // 2
            a, b = scale * bounds[u][0], bounds[v][1]
            coef = [Q(0)] * n
            coef[u] += a * warm[u]
            coef[v] -= b * cool[v]
            links.append((f"{i}/{j}", coef, b - a))
    if drift == 0:
        lo, hi = start, top
        for _, row, rhs in links:
            slope = sum(row)
            if slope > 0:
                hi = min(hi, rhs / slope)
            elif slope < 0:
                lo = max(lo, rhs / slope)
            elif rhs < 0:
                return None
        return [lo] * n if lo <= hi else None

    # Start at the lower coefficients and add one common feasibility slack.
    shifted = [(name, row, rhs - start * sum(row)) for name, row, rhs in links]
    slack = max([Q(0), *(-rhs for _, _, rhs in shifted)])
    box = [(f"box/{i}", tuple(Q(j == i) for j in range(n + 1)), bound)
           for i, bound in enumerate([top - start] * n + [slack])]
    for first, second in pairwise(range(n)):
        for i, j in ((first, second), (second, first)):
            row = [Q(0)] * (n + 1)
            row[i], row[j] = Q(1), Q(-1)
            box.append((f"step/{i}/{j}", row, drift))
    modified = [(name, [*row, Q(1)], rhs + slack) for name, row, rhs in shifted]
    answer, _, _ = cut_solve(box, modified, [Q(0)] * n + [Q(1)], rounds)
    return [start + x for x in answer[:-1]] if answer[-1] == slack else None
