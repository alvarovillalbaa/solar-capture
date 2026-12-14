"""Fit ordered responses on past links and propagate the two extremal forecasts."""

from fractions import Fraction as Q
from math import ceil, floor

from source import parent_modules


def prefix_max(anchors, points):
    """Evaluate two-dimensional prefix maxima with non-strict comparisons."""
    updates = sorted(anchors)
    queries = sorted(range(len(points)),key=points.__getitem__)
    ranks = {y: i+1 for i,y in enumerate(sorted({y for _,y in points} | {y for _,y,_ in anchors}))}
    tree = [None]*(len(ranks)+1)
    result = [None]*len(points)
    cursor = 0
    for i in queries:
        x,y = points[i]
        while cursor < len(updates) and updates[cursor][0] <= x:
            _,axis,value = updates[cursor]
            k = ranks[axis]
            while k < len(tree):
                if tree[k] is None or value>tree[k]:
                    tree[k] = value
                k += k & -k
            cursor += 1
        k = ranks[y]
        while k:
            value = tree[k]
            if value is not None and (result[i] is None or value>result[i]):
                result[i] = value
            k -= k & -k
    return result


def fit(calibration, arm, protocol):
    _, solver, _ = parent_modules()
    envelope = solver.Envelope(calibration,ordered=True,normalized=False)
    if arm=='steady':
        return Q(0), solver.steady(envelope)
    report = solver.optimize(envelope,Q(protocol['memory_upper_closed']),protocol['active_line_limit'])
    return report['parameter'],report


def extend(training, queries, coefficient, error):
    bands = [(p.point, p.current-coefficient*p.previous) for p in training]
    lower = prefix_max([(x,y,d-error) for (x,y),d in bands],queries)
    flipped = [(-x,-y,-d-error) for (x,y),d in bands]
    upper = prefix_max(flipped,[(-x,-y) for x,y in queries])
    train_upper = prefix_max(flipped,[(-x,-y) for (x,y),_ in bands])
    cap = -min(train_upper)
    ranges = [(max(Q(0),lo) if lo is not None else Q(0), -hi if hi is not None else cap)
              for lo,hi in zip(lower,upper,strict=True)]
    if any(not 0<=a<=b<=cap for a,b in ranges):
        raise ValueError('training strip extension inconsistent')
    return cap, sum(x is None for x in upper), ranges


def bracket(value, scale):
    return floor(value*scale),ceil(value*scale)


def predict(links, side, coefficient, drive, scale):
    states = None
    last = None
    result = []
    for (left,right),(a,b) in zip(links,drive,strict=True):
        if last != left.source_row:
            states = [bracket(left.backside,scale)]*2
        forcing = left if side=='left' else right
        ambient = (1-coefficient)*forcing.air
        updated = []
        for (lo,hi), increment in zip(states,(a,b),strict=True):
            now = (floor(coefficient*lo+(ambient+increment)*scale),
                   ceil(coefficient*hi+(ambient+increment)*scale))
            updated.append(now)
        states = updated
        result.append([right.source_row,*states[0],*states[1]])
        last = right.source_row
    return result


def result_for(earlier, later, side, arm, protocol):
    record, _, _ = parent_modules()
    training = list(record.samples(earlier,side))
    forcing = (left if side=='left' else right for left,right in later)
    queries = [(row.G,-row.wind) for row in forcing]
    a, fit_data = fit(training,arm,protocol)
    error = fit_data['error_K']
    cap, outside, drive = extend(training,queries,a,error)
    return {'coefficient':str(a),'training_error_K':str(error),
            'cap_scaled_rise_K':str(cap),'active_training_rows':fit_data['active_rows'],
            'queries_without_training_successor':outside,
            'forecasts':predict(later,side,a,drive,protocol['forecast_ticks_per_K'])}
