"""Local reflective guide, exact terminal closure and two capacity cuts."""

from collections import Counter
from fractions import Fraction as Q
from itertools import accumulate


def guide(a, half):
    reflected = [*reversed(a[:half]), *a, *reversed(a[-half:])]
    window = 2*half+1
    total = sum(reflected[:window-1])
    values = []
    for left in range(len(a)):
        last = reflected[left+window-1]
        total += last
        values.append(2*total-reflected[left]-last)
        total -= reflected[left]
    return values


def closing_offset(local, lower, upper, total):
    increments = Counter()
    for point, lo, hi in zip(local, lower, upper, strict=True):
        if lo < hi:
            increments[lo-point] += 1
            increments[hi-point] -= 1
    remaining = total-sum(lower)
    if not increments:
        if remaining:
            raise ValueError("singleton tube must close")
        return Q(0)
    shifts = sorted(increments)
    prior, slope = shifts[0], 0
    for shift in shifts:
        if slope:
            gain = (shift-prior)*slope
            if remaining <= gain:
                return prior+Q(remaining,slope)
            remaining -= gain
        if remaining == 0:
            return Q(shift)
        slope += increments[shift]
        prior = shift
    raise ValueError("energy target lies outside the converter envelopes")


def envelope_cut(observed, q, p, cap, power):
    r, b = power.denominator, power.numerator
    store = shed = largest = 0
    for obs, low, high in zip(observed, q, p, strict=True):
        store = max(0, store+obs*r-min(cap*r,low*r+b))
        shed = max(0, shed+max(0,high*r-b)-obs*r)
        largest = max(largest, store, shed)
    return Q(largest, r*360000)


def contrast_cut(a, step, cap):
    prefix = list(accumulate(a, initial=0))
    gain = 0
    witness = None
    for length in range(1, (cap+step-1)//step):
        limit = step*length**2
        for mid in range(length, len(a)-length+1):
            difference = abs(prefix[mid+length]-2*prefix[mid]+prefix[mid-length])-limit
            if difference > gain:
                gain = difference
                witness = [mid, length]
    return Q(gain, 720000), witness


def schedule(a, q, p, cap, power, half):
    kernel = 4*half
    scale = kernel*power.denominator
    b = power.numerator*kernel
    local = [v*power.denominator for v in guide(a,half)]
    lower = [max(0,v*scale-b) for v in p]
    upper = [min(cap*scale,v*scale+b) for v in q]
    shift = closing_offset(local, lower, upper, scale*sum(a))
    s, div = shift.numerator, shift.denominator
    stock = minimum = maximum = 0
    for a_i, baseline, lo, hi in zip(a, local, lower, upper, strict=True):
        export = min(hi*div, max(lo*div, baseline*div+s))
        stock += a_i*scale*div-export
        minimum, maximum = min(minimum,stock), max(maximum,stock)
    if stock:
        raise ValueError("local schedule did not reproduce the cap-only energy")
    return shift, [Q(minimum,scale*div*360000),Q(maximum,scale*div*360000)]
