"""Exact energy overestimation curves for nested aggregation windows."""

from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256


BINS_PER_BLOCK = 90
POWER_SCALE = 1000 * BINS_PER_BLOCK
ENERGY_SCALE = POWER_SCALE * 360


def accumulate(histograms, quarter_hour, multiples):
    if len(quarter_hour) != BINS_PER_BLOCK:
        raise ValueError("complete ninety-bin group")
    for group in multiples:
        scale = BINS_PER_BLOCK // group
        for start in range(0, BINS_PER_BLOCK, group):
            mean = sum(quarter_hour[start:start + group]) * scale
            histograms[group][mean] += group


def curve(histograms, multiples, caps):
    fine, *coarse = (histograms[n] for n in multiples)
    fine_count = sum(fine.values())
    total = sum(p * n for p, n in fine.items())
    if not fine_count or any(sum(h.values()) != fine_count
                             or sum(p * n for p, n in h.items()) != total for h in coarse):
        raise ValueError("equal support and uncapped energy")
    limit_watts = {w * POWER_SCALE: str(w) for w in caps}
    knots = sorted(set.union({0, *limit_watts}, fine.keys(), *(h.keys() for h in coarse)))
    levels = [0] * len(coarse)
    slopes = [0] * len(coarse)
    peaks = [[-1, None, None] for _ in coarse]
    tapes = [sha256() for _ in coarse]
    cumulative_fine, fine_slope, last = 0, fine_count, 0
    anchors = {}
    for c in knots:
        width = c - last
        cumulative_fine += width * fine_slope
        fine_slope -= fine[c]
        for i, (hist, record) in enumerate(zip(coarse, peaks, strict=True)):
            levels[i] += slopes[i] * width
            slopes[i] += fine[c] - hist[c]
            value = levels[i]
            if value > record[0]:
                record[:] = value, c, c
            elif value == record[0]:
                record[2] = c
            tapes[i].update(f"{c}|{value}\n".encode("ascii"))
        if any(a > b for a, b in zip((0, *levels), levels)):
            raise ValueError("concavity of nested averaging")
        if c in limit_watts:
            anchors[limit_watts[c]] = {
                "native_Wh": Q(cumulative_fine, ENERGY_SCALE),
                "bias_Wh": {str(step * 10): Q(value, ENERGY_SCALE)
                            for step, value in zip(multiples[1:], levels, strict=True)},
            }
        last = c
    if cumulative_fine != total or fine_slope or any([*slopes, *levels]):
        raise ValueError("zero terminal bias and preserved native energy")
    result = {}
    for (value, lo, hi), tape, step in zip(peaks, tapes, multiples[1:], strict=True):
        result[str(step * 10)] = {"maximum_Wh": Q(value, ENERGY_SCALE),
                                 "first_maximizing_cap_W": Q(lo, POWER_SCALE),
                                 "last_maximizing_cap_W_at_knots": Q(hi, POWER_SCALE),
                                 "curve_sha256": tape.hexdigest()}
    return {"native_bins": fine_count, "native_uncapped_Wh": Q(total, ENERGY_SCALE),
            "union_knots_with_registered_caps": len(knots), "maxima": result, "at_caps": anchors}


def histograms(multiples):
    return {n: Counter() for n in multiples}
