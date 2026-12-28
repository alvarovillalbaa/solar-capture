"""The necessary inequality from two opposing irradiance transfers."""

from fractions import Fraction
from typing import NamedTuple


class Transfer(NamedTuple):
    scale: Fraction
    warm_source_delta: Fraction
    cool_destination_delta: Fraction
    source_light: Fraction
    destination_light: Fraction


def product(v, w):
    return v[0] * w[0], v[0] * w[1] + v[1] * w[0], v[1] * w[1]


def cleared_margin(outbound, returning, width, correction, residual):
    a, b = outbound, returning
    u = (a.scale, a.scale * a.warm_source_delta)
    v = (b.scale, b.scale * b.warm_source_delta)
    p = (1 + width * a.cool_destination_delta, a.cool_destination_delta)
    q = (1 + width * b.cool_destination_delta, b.cool_destination_delta)
    terms = (product(u, v), product(v, p), product(p, q))
    weights = (correction + a.source_light - residual,
               b.source_light - a.destination_light - 2 * residual,
               -correction - b.destination_light - residual)
    return tuple(sum(value * weight for value, weight in zip(column, weights, strict=True))
                 for column in zip(*terms, strict=True))


def minimum_candidates(polynomial, lo, hi):
    c, b, a = polynomial
    candidates = {lo, hi}
    if a > 0 and lo < -b / (2 * a) < hi:
        candidates.add(-b / (2 * a))
    return [(x, (a * x + b) * x + c) for x in sorted(candidates)]


def certificate(pairs, index, domain, width, cap, residual):
    lo, hi = domain[0], domain[1] - width
    endpoints = []
    for edge in (-cap, cap):
        polynomial = cleared_margin(*pairs[index], width, edge, residual)
        endpoints.append({"correction_W_m2": edge, "coefficients_in_ascending_order": polynomial,
                          "extremum_candidates": minimum_candidates(polynomial, lo, hi)})
    return {"outbound_returning_index": index, "width_per_K": width, "target_residual_W_m2": residual,
            "band_start_domain_per_K": [lo, hi], "cap_endpoints": endpoints}


def positive_everywhere(record):
    return all(value > 0 for edge in record["cap_endpoints"] for _, value in edge["extremum_candidates"])
