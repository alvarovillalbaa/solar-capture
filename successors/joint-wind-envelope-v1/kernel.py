"""Sharp two-moment bounds with finite profiles and affine duals."""
from fractions import Fraction as F


def require(condition, why):
    if not condition:
        raise ValueError(why)


def pack(value):
    if isinstance(value, F):
        return str(value)
    if isinstance(value, dict):
        return {k: pack(v) for k, v in value.items()}
    if isinstance(value, list):
        return [pack(v) for v in value]
    return value


def atoms(rows):
    return [[weight, g, v] for weight, g, v in rows if weight > 0]


def envelope(g, w, a, b, G, V):
    require(a > 0 and b > 0 and G > 0 and V > 0 and 0 <= g <= G and 0 <= w <= V, 'joint support/positive reference domain')
    if g == 0:
        zero = [[F(1), F(0), w]]
        return {'lower': F(0), 'mean_hold': F(0), 'upper': F(0), 'lower_dual': [F(0), F(0), F(0)],
            'upper_dual': [1 / a, F(0), F(0)], 'lower_profile': zero, 'upper_profile': zero, 'lower_branch': 'ZERO_IRRADIANCE', 'upper_branch': 'ZERO_IRRADIANCE'}
    p = g / G
    if w <= p * V:
        t = w / p
        D = a + b * t
        low = g / D
        low_dual = [(a + 2 * b * t) / (D * D), -G * b / (D * D), F(0)]
        low_atoms = atoms([(p, G, t), (1 - p, F(0), F(0))])
        low_branch = 'TANGENT_ON_ACTIVE_IRRADIANCE'
    else:
        low = g / (a + b * V)
        low_dual = [1 / (a + b * V), F(0), F(0)]
        low_atoms = atoms([(p, G, V), (1 - p, F(0), (w - p * V) / (1 - p))])
        low_branch = 'MAXIMUM_ACTIVE_WIND'
    if w <= (1 - p) * V:
        high = g / a
        high_dual = [1 / a, F(0), F(0)]
        high_atoms = atoms([(p, G, F(0)), (1 - p, F(0), w / (1 - p))]) if p < 1 else [[F(1), G, F(0)]]
        high_branch = 'ALL_WIND_OUTSIDE_ACTIVE_IRRADIANCE'
    else:
        c = b / (a * (a + b * V))
        high_dual = [1 / (a + b * V), -c * G, c * G * V]
        high = sum(x * y for x, y in zip(high_dual, [g, w, F(1)], strict=True))
        q = (w - (1 - p) * V) / V
        high_atoms = atoms([(p - q, G, F(0)), (q, G, V), (1 - p, F(0), V)])
        high_branch = 'ENDPOINT_WIND_MIXTURE'
    nominal = g / (a + b * w)
    require(0 <= low <= nominal <= high, 'sharp bound order failed')
    return {'lower': low, 'mean_hold': nominal, 'upper': high, 'lower_dual': low_dual, 'upper_dual': high_dual,
        'lower_profile': low_atoms, 'upper_profile': high_atoms, 'lower_branch': low_branch, 'upper_branch': high_branch}


def certificate(row, parameters):
    a, b, G, V = [F(parameters[k]) for k in ['U0', 'U1', 'maximum_POA', 'maximum_wind10m']]
    g, w, air = row['incident_POA_mean'], row['wind10m_mean'], row['ambient_mean_C']
    base = {k: row[k] for k in ['site_id', 'source_midpoint_UTC', 'year', 'month', 'source_Int_flag']}
    base.update(incident_POA_mean=str(g), wind10m_mean=str(w), ambient_mean_C=str(air))
    if not (0 <= g <= G and 0 <= w <= V):
        return {**base, 'status': 'OUTSIDE_DECLARED_JOINT_SUPPORT', 'proof': None}
    proof = envelope(g, w, a, b, G, V)
    for name in ['lower_profile', 'upper_profile']:
        profile = proof[name]
        require(sum(x[0] for x in profile) == 1 and all(0 <= x[1] <= G and 0 <= x[2] <= V for x in profile), 'profile support/normalization failed')
        require(sum(x[0] * x[1] for x in profile) == g and sum(x[0] * x[2] for x in profile) == w, 'profile means failed')
        objective = sum(x[0] * x[1] / (a + b * x[2]) for x in profile)
        require(objective == proof['lower' if name == 'lower_profile' else 'upper'], 'profile attainment failed')
    return {**base, 'status': 'SHARP_ATTAINED_MODEL_MEAN_BOUNDS', 'proof': pack(proof)}


def scaled_pair(value, digits):
    x = F(value) * 10 ** digits
    low = x.numerator // x.denominator
    high = -((-x.numerator) // x.denominator)
    return low, high


def display(value, upper=False, digits=6):
    low, high = scaled_pair(value, digits)
    n = high if upper else low
    sign = '-' if n < 0 else ''
    n = abs(n)
    scale = 10 ** digits
    return sign + str(n // scale) + '.' + str(n % scale).zfill(digits)


def csv_row(cert):
    result = {k: cert[k] for k in ['site_id', 'source_midpoint_UTC', 'source_Int_flag', 'status']}
    result.update(lower_mean_down_C=None, constant_mean_down_C=None, constant_mean_up_C=None, upper_mean_up_C=None, width_up_K=None)
    if cert['proof'] is not None:
        proof, air = cert['proof'], F(cert['ambient_mean_C'])
        low, mean, high = [F(proof[k]) for k in ['lower', 'mean_hold', 'upper']]
        result.update(lower_mean_down_C=display(air + low), constant_mean_down_C=display(air + mean),
            constant_mean_up_C=display(air + mean, True), upper_mean_up_C=display(air + high, True), width_up_K=display(high - low, True))
    return result
