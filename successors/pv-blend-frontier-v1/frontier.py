"""Exact convex error frontiers for one-dimensional forecast mixtures."""

from bisect import bisect_right
from collections import defaultdict
from fractions import Fraction as Q
from itertools import pairwise

from blend_source import need


def value(curve, x):
    i = bisect_right(curve,x,key=lambda knot:knot[0])-1
    if i==len(curve)-1:
        return curve[i][1]
    need(i>=0,'abscissa inside curve domain')
    (left,a),(right,b) = curve[i:i+2]
    return a+(b-a)*(x-left)/(right-left)


def mean_curve(rows):
    n = len(rows)
    slope = sum(b if a>0 or (not a and b>0) else -b for a,b in rows)
    level = sum(abs(a) for a,_ in rows)
    events = defaultdict(lambda: Q(0))
    for a,b in rows:
        if b and 0<(root:=-a/b)<1:
            events[root] += 2*abs(b)
    result = [(Q(0),level/n)]
    left = Q(0)
    for x,jump in sorted(events.items())+[(Q(1),Q(0))]:
        level += slope*(x-left)
        result.append((x,level/n))
        left = x
        slope += jump
    return result


def maximum_curve(rows):
    intercepts = {}
    for a,b in rows:
        for c,d in ((a,b),(-a,-b)):
            intercepts[d] = max(c,intercepts.get(d,c))
    stack = []
    for m,b in sorted(intercepts.items()):
        start = None
        while stack:
            n,c,left = stack[-1]
            start = (c-b)/(m-n)
            if left is None or start>left:
                break
            stack.pop()
        stack.append((m,b,start if stack else None))
    result = []
    for i,(m,b,start) in enumerate(stack):
        lo = max(start,Q(0)) if start is not None else Q(0)
        next_start = stack[i+1][2] if i+1<len(stack) else Q(1)
        hi = min(next_start,Q(1))
        if lo<hi:
            result.append((lo,m*lo+b))
            if hi==1:
                result.append((hi,m+b))
    need(result[0][0]==0 and result[-1][0]==1,'complete maximum envelope')
    return result


def minimum(curve):
    return min(curve,key=lambda p:(p[1],p[0]))


def sublevel(curve, cap):
    eligible = [x for x,y in curve if y<=cap]
    for (left,a),(right,b) in pairwise(curve):
        if min(a,b)<cap<max(a,b):
            eligible.append(left+(cap-a)*(right-left)/(b-a))
    need(eligible,'nonempty declared guard')
    return min(eligible),max(eligible)


def choose(primary, guard, cap):
    lo,hi = sublevel(guard,cap)
    knots = [(lo,value(primary,lo)),(hi,value(primary,hi))]
    return minimum(knots+[p for p in primary if lo<p[0]<hi])[0]


def efficient(mean, maximum):
    start,_ = minimum(maximum)
    stop,_ = minimum(mean)
    selected = {start,stop}
    lo,hi = sorted(selected)
    selected.update(x for curve in (mean,maximum) for x,_ in curve if lo<x<hi)
    by_cap = {}
    for w in sorted(selected,reverse=stop<start):
        error,average = value(maximum,w),value(mean,w)
        by_cap[error] = min(by_cap.get(error,average),average)
    result = []
    for cap, mean_error in sorted(by_cap.items()):
        need(not result or mean_error<=result[-1][1], 'nonincreasing mean along the frontier')
        if not result or mean_error<result[-1][1]:
            result.append((cap, mean_error))
    return result


def scores(rows, weight):
    absolute = [abs(a+weight*b) for a,b in rows]
    return {'weight':weight,'MAE_K':sum(absolute)/len(absolute),'maximum_K':max(absolute)}


def choices(rows, mean, maximum):
    return {name:scores(rows,w) for name,w in (
        ('minimax_at_steady_mae',choose(maximum,mean,mean[0][1])),
        ('mae_at_steady_worst',choose(mean,maximum,maximum[0][1])))}


def pooled(frontiers, sizes):
    low = max(f[0][0] for f in frontiers)
    caps = sorted({low}|{x for f in frontiers for x,_ in f if x>=low})
    return [(level,sum(n*value(f,level) for f,n in zip(frontiers,sizes,strict=True))/sum(sizes)) for level in caps]


def cap_for_mean(curve, ceiling):
    first,error = curve[0]
    if error<=ceiling:
        return first
    for (lo,a),(hi,b) in pairwise(curve):
        if b<=ceiling:
            return lo+(a-ceiling)*(hi-lo)/(a-b)
    raise ValueError('steady feasible mean bound missing')
