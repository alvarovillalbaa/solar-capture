"""Exact contrast bounds under bounded shared-to-independent reading offsets."""

from fractions import Fraction as Q
from functools import cache
from math import prod


def light(g):
    return g/1000 if g >= 125 else g*g/125000


def temperature(t, gamma):
    return 1 + gamma*(t-25)


@cache
def vertices(half, drift):
    reach = 2*half*drift
    return sorted({(-half, -half), (half, half),
                   (-half, -half+reach), (half, half-reach),
                   (-half+reach, -half), (half-reach, half)})


def factor(before, after, half, drift, response):
    values = [response(after + y)/response(before + x) for x,y in vertices(half, drift)]
    return min(values), max(values)


def scale_ratio(before, after, widths, drift, coefficients):
    p, g, t = widths
    el = factor(before[0], after[0], p, drift, lambda x: x)
    irradiance = factor(after[1], before[1], g, drift, light)
    thermal = [factor(after[2], before[2], t, drift, lambda x: temperature(x, gamma))
               for gamma in coefficients]
    return el[0]*irradiance[0]*min(x[0] for x in thermal), el[1]*irradiance[1]*max(x[1] for x in thermal)


def daily_box(sample, widths, coefficients):
    p, g, t = sample
    dp, dg, dt = widths
    factors = [temperature(t+delta,gamma) for gamma in coefficients for delta in (-dt,dt)]
    return (p-dp)/(light(g+dg)*max(factors)), (p+dp)/(light(g-dg)*min(factors))


def critical_drift(static, independent, ratio, ticks):
    def compatible(bounds):
        return bounds[0] <= 1 <= bounds[1]

    if compatible(static):
        return [0, 0]
    if not compatible(independent):
        return None
    lo, hi = 0, ticks
    while hi-lo > 1:
        mid = (lo+hi)//2
        if compatible(ratio(Q(mid,ticks))):
            hi = mid
        else:
            lo = mid
    return [lo, hi]


def meaning(bounds, margin):
    lo, hi = bounds
    return "increase" if lo > 1+margin else "decrease" if hi < 1-margin else "unresolved"


def supported(left, right, widths, coefficients):
    dp, dg, dt = widths
    return all(reading > dp and irradiance > dg
               and all(temperature(temp+d,gamma)>0 for gamma in coefficients for d in (-dt,dt))
               for reading,irradiance,temp in (left,right))
