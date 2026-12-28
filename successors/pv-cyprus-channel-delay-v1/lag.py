"""Exact ratio scoring and compatibility with one continuous irradiance shift."""

from fractions import Fraction as Q
from itertools import product


def shifted(g, seconds, period):
    minus, first, last, plus = g
    a, b = (minus,first) if seconds < 0 else (last,plus)
    weight = Q(abs(seconds),period)
    return first + weight*(a-first), last + weight*(b-last)


def score(g, temperature, power, seconds, period, gamma, tick_scale):
    left,right = shifted(g,seconds,period)
    t0,t1 = temperature
    early,late = (1+gamma*(t0-25))*left,(1+gamma*(t1-25))*right
    return tuple(round(2*tick_scale*abs(p1*early-p0*late)/(p1*early+p0*late))
                 for p0,p1 in zip(*power,strict=True))


def halfspace(interval, at_left, at_right, x_left, x_right):
    if interval is None or min(at_left,at_right)>0:
        return None
    if max(at_left,at_right)<=0:
        return interval
    zero = (x_left*at_right-x_right*at_left)/(at_right-at_left)
    return overlap(interval,(x_left,zero) if at_left<=0 else (zero,x_right))


def overlap(a,b):
    left,right = max(a[0],b[0]),min(a[1],b[1])
    return (left,right) if left<=right else None


def compatibility(g, t, p, widths, gamma, margin, period):
    """Return all lags satisfying relaxed two-channel scale continuity."""
    e, h, c = widths
    p0,p1 = p
    allowed_low = max((1-margin)*(x-e)/(y+e) for x,y in zip(p0,p1,strict=True))
    allowed_high = min((1+margin)*(x+e)/(y-e) for x,y in zip(p0,p1,strict=True))
    if allowed_low>allowed_high:
        return []
    t0,t1 = t
    factors = [(1+q*(t0+u-25))/(1+q*(t1+v-25))
               for q,u,v in product(gamma,(-c,c),(-c,c))]
    lo,hi = min(factors),max(factors)
    def signs(pair):
        a,b = pair
        return lo*(a-h)-allowed_high*(b+h), allowed_low*(b-h)-hi*(a+h)
    nodes = (-Q(period),Q(0),Q(period))
    pieces = []
    for left,right in zip(nodes,nodes[1:]):
        a,b = signs(shifted(g,left,period)),signs(shifted(g,right,period))
        possible = (left,right)
        for sign0,sign1 in zip(a,b,strict=True):
            possible = halfspace(possible,sign0,sign1,left,right)
        if possible is not None:
            if pieces and pieces[-1][1]==possible[0]:
                pieces[-1]=(pieces[-1][0],possible[1])
            else:
                pieces.append(possible)
    return pieces


def common(sets, period):
    current = [(-Q(period),Q(period))]
    for boxes in sets:
        current = [selection for a,b in product(current,boxes)
                   if (selection:=overlap(a,b)) is not None]
    return current


def simultaneous(sets, period):
    probes = {Q(0),-Q(period),Q(period)}
    probes.update(point for interval_set in sets for interval in interval_set for point in interval)
    count,_,lag = max((sum(any(a<=x<=b for a,b in boxes) for boxes in sets),-abs(x),x) for x in probes)
    return count,lag
