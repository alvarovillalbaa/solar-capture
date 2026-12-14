"""Exact piecewise-linear support of the ramp-constrained export polytope."""

from bisect import bisect_right
from fractions import Fraction as Q
from itertools import pairwise


def stock_ticks(generation, export, charge, eta):
    a,b = eta.numerator,eta.denominator
    difference = generation-export
    return min(a*charge,a*difference,b*difference)


def support_profile(trace, charge, discharge, cap, ramp, eta, weight):
    x,y = [0,cap],[0,0]
    high = left = 0
    right = cap
    backs = []
    for generation in trace:
        backs.append((left,right))
        upper = min(cap,generation+discharge,x[-1]+ramp)
        knots = {0,upper,*[k for k in (generation-charge,generation,left-ramp,right+ramp) if 0 < k < upper]}
        knots.update(k-ramp for k in x if 0 < k-ramp < upper and k < left)
        knots.update(k+ramp for k in x if 0 < k+ramp < upper and k > right)

        def previous(at):
            if left-ramp <= at <= right+ramp:
                return high
            old = at+ramp if at < left-ramp else at-ramp
            j = bisect_right(x,old)-1
            if old == x[j]:
                return y[j]
            return y[j]+(old-x[j])*((y[j+1]-y[j])//(x[j+1]-x[j]))

        curve = []
        for at in sorted(knots):
            h = previous(at)+weight.denominator*eta.denominator*at+weight.numerator*stock_ticks(generation,at,charge,eta)
            while len(curve) > 1:
                (a,p),(b,q) = curve[-2:]
                if (q-p)*(at-b) != (h-q)*(b-a):
                    break
                curve.pop()
            curve.append((at,h))
        x,y = zip(*curve,strict=True)
        high = max(y)
        left = x[y.index(high)]
        right = x[len(y)-1-y[::-1].index(high)]
    out = []
    at = left
    for a,b in reversed(backs):
        out.append(at)
        at = min(at+ramp,max(a,at-ramp)) if at-ramp <= b else at-ramp
    out.reverse()
    gain = sum(stock_ticks(g,e,charge,eta) for g,e in zip(trace,out,strict=True))
    if weight.denominator*eta.denominator*sum(out)+weight.numerator*gain != high:
        raise ValueError("ramp support backtrack must attain its exact objective")
    return {"export_mW":out,"sum_export_mW_bins":sum(out),"stock_gain_ticks":gain}


def cyclic_maximum(trace, charge, discharge, cap, ramp, eta, max_probes):
    probes = 0

    def at(weight):
        nonlocal probes
        probes += 1
        if probes > max_probes:
            raise ValueError("registered ramp-support probes exhausted")
        return support_profile(trace,charge,discharge,cap,ramp,eta,weight)

    left = at(Q(0))
    if left["stock_gain_ticks"] >= 0:
        return Q(0),[left],Q(0),probes
    right_price = Q(1)
    right = at(right_price)
    while right["stock_gain_ticks"] < 0:
        left = right
        right_price *= 2
        right = at(right_price)
    if not right["stock_gain_ticks"]:
        return right_price,[right],Q(0),probes
    while True:
        x,y = (row["stock_gain_ticks"] for row in (left,right))
        a,b = (row["sum_export_mW_bins"] for row in (left,right))
        price = Q((a-b)*eta.denominator,y-x)
        chosen = at(price)
        stock, service = chosen["stock_gain_ticks"],chosen["sum_export_mW_bins"]
        if not stock:
            return price,[chosen],Q(0),probes
        if (service-a)*eta.denominator+price*(stock-x) == 0:
            return price,[left,right],Q(-x,y-x),probes
        if stock < 0:
            left = chosen
        else:
            right = chosen
