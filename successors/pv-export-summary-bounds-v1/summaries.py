"""Attainable cap-energy envelopes on the integer milliwatt support."""

from collections import Counter
from itertools import groupby


def extremes(n, total, lo, hi):
    if n == 0:
        if total:
            raise ValueError("empty box with positive total")
        return Counter(), Counter()
    if not n * lo <= total <= n * hi:
        raise ValueError("infeasible count and sum")
    if lo == hi:
        return Counter({lo: n}), Counter({lo: n})
    high_count, extra = divmod(total - n * lo, hi - lo)
    lower = Counter()
    if high_count:
        lower[hi] = high_count
    if extra:
        lower[lo + extra] = 1
    if n > high_count + bool(extra):
        lower[lo] = n - high_count - bool(extra)
    middle, residual = divmod(total, n)
    upper = Counter({middle: n - residual})
    if residual:
        upper[middle + 1] = residual
    return lower, upper


def summaries(block, cap, widths):
    power = sorted(block)
    lo, hi = power[0], power[-1]
    if not 0 <= lo <= hi <= cap:
        raise ValueError("registered power support")
    n, total = len(power), sum(power)
    yield "mean", extremes(n, total, 0, cap), 0
    if lo == hi:
        fixed = Counter({lo: n})
        yield "attained_extrema", (fixed, fixed), 0
        for width in widths:
            yield f"bands_{width // 1000}", (fixed, fixed), 0
        return
    fixed = Counter((lo, hi))
    rest = power[1:-1]
    yield "attained_extrema", tuple(fixed + h for h in extremes(n - 2, total - lo - hi, lo, hi)), 0
    for width in widths:
        lows, highs, occupied = fixed.copy(), fixed.copy(), 0
        for band, entries in groupby(rest, key=lambda x: x // width):
            group = list(entries)
            low = max(lo, band * width)
            high = min(hi, (band + 1) * width - 1)
            below, above = extremes(len(group), sum(group), low, high)
            lows.update(below)
            highs.update(above)
            occupied += 1
        yield f"bands_{width // 1000}", (lows, highs), occupied
