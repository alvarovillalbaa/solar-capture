"""Exact sample arithmetic; no time integration or calibration."""
from fractions import Fraction as F
from math import isqrt


def predict(air, irradiance, wind, a, b):
    assert irradiance >= 0 and wind >= 0 and a > 0 and b >= 0
    return air+irradiance/(a+b*wind)


def sqrt_box(value, digits=9):
    assert value >= 0
    scale = 10**digits
    lower = isqrt(value.numerator*scale*scale//value.denominator)
    upper = lower if F(lower, scale)**2 == value else lower+1
    return [str(F(lower, scale)), str(F(upper, scale))]


def mean_box(values, bits=80):
    """Exact per-value dyadic rounding avoids enormous cohort denominators."""
    scale = 1 << bits
    lower = upper = 0
    for value in values:
        q, rem = divmod(value.numerator*scale, value.denominator)
        lower += q
        upper += q+bool(rem)
    return [str(F(lower, scale*len(values))), str(F(upper, scale*len(values)))]


def group(points, a, b):
    n = len(points)
    assert n
    mean = lambda values: sum(values, F(0))/n
    G = [p['Gpoa'] for p in points]
    wind = [p['WIND_SPEED'] for p in points]
    air = [p['AIR_TEMP'] for p in points]
    D = [a+b*w for w in wind]
    mg, md, ma = mean(G), mean(D), mean(air)
    point_mean = ma+mean([g/d for g, d in zip(G, D)])
    at_means = ma+mg/md
    jensen = mg*mean([(d-md)**2/d for d in D])/md**2
    covariance = mean([g/d for g, d in zip(G, D)])-mg*mean([1/d for d in D])
    assert jensen >= 0 and point_mean-at_means == jensen+covariance
    return {'point_mean': point_mean, 'at_sample_means': at_means, 'aggregation_delta': point_mean-at_means,
        'Jensen_component': jensen, 'covariance_component': covariance}
