"""Summarize the crossed endpoint forcing and exact continuous optima."""

from fractions import Fraction as Q

from timing_source import maximum_curve, mean_curve, minimum, scores

METRICS = ('MAE_K','maximum_K')
PROBES = {'beginning':Q(0),'midpoint':Q(1,2),'ending':Q(1)}


def measures(rows):
    probes = {name:scores(rows,w) for name,w in PROBES.items()}
    for field,solver in zip(METRICS,(mean_curve,maximum_curve),strict=True):
        weight,_ = minimum(solver(rows))
        probes[f'minimum_{field}'] = scores(rows,weight)
    return probes


def decomposition(arms,kinds):
    result = {}
    for arm in kinds:
        A,B = [arms[f'{side}_{arm}'] for side in ('left','right')]
        result[arm] = {}
        for m in METRICS:
            a,b = A['beginning'][m],A['ending'][m]
            c,d = B['beginning'][m],B['ending'][m]
            result[arm][m] = {'matched_gain':a-d,'timing_gain_left_fit':a-b,'timing_gain_right_fit':c-d,
                              'timing_contribution':(a-b+c-d)/2,'calibration_contribution':(a-c+b-d)/2,
                              'interaction':a-b-c+d}
    return result
