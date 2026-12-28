"""Score matched forecasts using closed intervals for the numerical error."""

from collections import Counter
from fractions import Fraction as Q


def error_bounds(y, low, high):
    return max(Q(0),low-y,y-high),max(abs(y-low),abs(y-high))


def errors(cases, scale):
    bounds = []
    coverage = Counter()
    for observation,forecast in cases:
        index,lo0,lo1,hi0,hi1 = forecast
        if index != observation.source_row or lo0>lo1 or hi0>hi1 or lo0>hi1:
            raise ValueError('forecast row alignment or endpoints')
        y = observation.backside
        midpoint_lo,midpoint_hi = Q(lo0+hi0,2*scale),Q(lo1+hi1,2*scale)
        bounds.append(error_bounds(y,midpoint_lo,midpoint_hi))
        if y<Q(lo0,scale) or y>Q(hi1,scale):
            coverage['outside'] += 1
        elif Q(lo1,scale)<=y<=Q(hi0,scale):
            coverage['inside'] += 1
        else:
            coverage['rounding_boundary'] += 1
    return bounds, dict(coverage)


def scores(errors_by_arm, coverage_by_arm):
    result = {}
    for arm, intervals in errors_by_arm.items():
        lower,upper = zip(*intervals,strict=True)
        result[arm] = {
            'steps':len(intervals),'MAE_K':[str(sum(v)/len(v)) for v in (lower,upper)],
            'max_abs_error_K':[str(max(v)) for v in (lower,upper)],
            'membership_in_fitted_range':coverage_by_arm[arm]}
    return result


def match(first, second):
    return dict(Counter('first_lower' if hi1<lo2 else 'second_lower' if hi2<lo1 else 'overlap'
                        for (lo1,hi1),(lo2,hi2) in zip(first,second,strict=True)))


def summaries(records, scale):
    arms = {}
    counts = {}
    for links, predictions in records:
        for name, steps in predictions.items():
            pairs = zip((right for _,right in links),steps,strict=True)
            bounds, coverage = errors(pairs,scale)
            arms.setdefault(name,[]).extend(bounds)
            counts.setdefault(name,Counter()).update(coverage)
    comparisons = [('left_memory','left_steady'),('right_memory','right_steady'),('left_memory','right_memory'),
                   ('left_memory','persistence')]
    return {'scores':scores(arms,{k:dict(v) for k,v in counts.items()}),
            'comparisons':{f'{a}_vs_{b}':match(arms[a],arms[b]) for a,b in comparisons}}
