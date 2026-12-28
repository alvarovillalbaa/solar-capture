"""Exact bounds on recoverable export with a finite lossy buffer."""

from fractions import Fraction as Q
from itertools import accumulate


WH = 360000


def local_profile(q, p, local_numerators, cap, power, shift, kernel):
    """Represent the frozen clipped local schedule with a common denominator."""
    div = shift.denominator
    scale = kernel*div
    c, b = cap*scale, power*scale
    delta = [min(min(c, lo*scale+b), max(0, hi*scale-b, base*div+shift.numerator))-lo*scale
             for lo,hi,base in zip(q,p,local_numerators,strict=True)]
    return scale, delta


def discharge_bound(a, q, cap, power, step):
    point = [max(0, value-min(cap, upper+power)) for value,upper in zip(a,q,strict=True)]
    prefix = list(accumulate(a, initial=0))
    width = (cap-1)//step
    best = [0]
    incoming = [0]
    for end, extra in enumerate(point,1):
        score, selected = best[-1]+extra,0
        for k in range(1, min(width,end//2)+1):
            begin = end-2*k
            margin = abs(prefix[end]-2*prefix[end-k]+prefix[begin])-step*k*k
            if margin > 0 and best[begin]+margin > score:
                score,selected = best[begin]+margin,k
        best.append(score)
        incoming.append(selected)
    end, windows = len(a),[]
    while end:
        k = incoming[end]
        if k:
            end -= 2*k
            windows.append([end,k])
        else:
            end -= 1
    return sum(point),best[-1],list(reversed(windows))


def lower_loss(point, absolute, headroom, efficiency):
    eta = Q(efficiency)
    return max(Q(0), (1-eta)*point-eta*headroom,
               ((1-eta)*absolute-2*eta*headroom)/(1+eta))/WH


def forward(gaps, delta, scale, grid, power, capacity, initial, efficiency, fraction):
    den = scale*grid
    eta, unit = efficiency.numerator,efficiency.denominator
    ceiling, pref, peak = capacity*den*unit,initial*den*unit,power*den
    stock = pref
    for gap,diff in zip(gaps,delta,strict=True):
        net = gap*den-diff*fraction
        if net < -peak:
            return False
        if net < 0:
            stock += net*unit
            if stock < 0:
                return False
        else:
            stock = min(ceiling,stock+min(peak,net)*eta)
    return stock >= pref


def bracket(gaps, delta, scale, grid, power, capacity, initial, efficiency, lower):
    def feasible(tick):
        return forward(gaps,delta,scale,grid,power,capacity,initial,efficiency,tick)

    if feasible(grid):
        return [grid,grid]
    upper = grid
    while upper-lower > 1:
        tick = (lower+upper)//2
        if feasible(tick):
            lower = tick
        else:
            upper = tick
    return [lower,upper]
