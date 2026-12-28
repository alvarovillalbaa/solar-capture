"""Extend the measured rectangular map only inside local supported triangles."""

from fractions import Fraction as Q

from matrix import interpolate, weights


def point_maps(grid, g, t):
    a = weights(grid.irradiance, g)
    b = weights(grid.temperatures, t)
    missing, prediction = interpolate(grid, g, t)
    if not missing:
        return "rectangular", prediction
    if len(a) != 2 or len(b) != 2 or len(missing) != 1:
        return "outside_local_hull", None

    p, q = next((gk, tk) for gk, _ in a for tk, _ in b if grid.cells[gk, tk][1] is None)
    i, u = next((gk, w) for gk, w in a if gk != p)
    j, v = next((tk, w) for tk, w in b if tk != q)
    if u + v < 1:
        return "outside_local_hull", None

    weighted = [(gx, grid.cells[gx, tx][1] * coef)
                for gx, tx, coef in ((i, j, u + v - 1), (i, q, 1 - v), (p, j, 1 - u))]
    return "triangle_added", (sum(y for _, y in weighted), g * sum(y / gx for gx, y in weighted))


def gain_fit(points):
    # Each point contains measured power and an unscaled positive prediction.
    ordered = sorted((y / p, p) for y, p in points)
    total = sum(weight for _, weight in ordered)
    below = Q(0)
    for candidate, weight in ordered:
        below += weight
        if 2 * below >= total:
            return candidate
    raise ValueError("Gain requires a nonempty positive calibration cohort")


def metrics(errors, reference):
    n = len(errors)
    return {
        "MAE_W": sum(map(abs, errors)) / n,
        "bias_W": sum(errors) / n,
        "maximum_abs_W": max(map(abs, errors)),
        "wins": sum(abs(a) < abs(b) for a, b in zip(errors, reference, strict=True)),
        "ties": sum(abs(a) == abs(b) for a, b in zip(errors, reference, strict=True)),
        "losses": sum(abs(a) > abs(b) for a, b in zip(errors, reference, strict=True)),
    }
