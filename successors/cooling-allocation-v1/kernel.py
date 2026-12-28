"""Root proposals plus exact sufficient certificates for the authored equations."""
from fractions import Fraction as Q
from itertools import product


def constants(inputs):
    p = {k: Q.from_float(v) for k, v in inputs['primitive_binary64_literals'].items()}
    p['w'] = Q(inputs['front_sky_view_exact'])
    return p


def cases(inputs):
    return [{'id': f'G{G:04d}-S{s:02d}-K{K:03d}-H{H:02d}',
             'G_W_m2': G, 'sky_below_air_K': s, 'K_W_m2K': K, 'H_W_m2K': H}
            for G, s, K, H in product(inputs['irradiance_W_m2'], inputs['sky_below_air_K'],
                                      inputs['internal_conductance_W_m2K'], inputs['combined_convection_W_m2K'])]


def context(case, p):
    G, K, H = map(Q, (case['G_W_m2'], case['K_W_m2K'], case['H_W_m2K']))
    air = p['air_K']; sky = air-case['sky_below_air_K']
    beta = p['efficiency']*(G if G > 125 else p['low_irradiance_factor']*G*G)
    return dict(p, G=G, K=K, H=H, sky=sky, beta=beta, b=-beta*p['gamma_per_K'],
                absorbed=p['absorptance']*G, ef=p['sigma_W_m2K4']*p['emissivity_front'],
                er=p['sigma_W_m2K4']*p['emissivity_back'],
                Bf=p['w']*sky**4+(1-p['w'])*air**4,
                Br=(1-p['w'])*sky**4+p['w']*air**4)


def dc(x, c):
    return c['beta']*(1+c['gamma_per_K']*(x-c['reference_K']))


def residual(x, y, h, c):
    transfer = c['K']*(x-y)
    return (c['absorbed']-dc(x, c)-h*(x-c['air_K'])-c['ef']*(x**4-c['Bf'])-transfer,
            transfer-(c['H']-h)*(y-c['air_K'])-c['er']*(y**4-c['Br']))


def domain(c):
    L, U, a, K, H = (c[k] for k in ('lower_K', 'upper_K', 'air_K', 'K', 'H'))
    if not (0 < L < a < U and L < c['sky'] < a and K > 0 and H > 0 and c['gamma_per_K'] < 0):
        raise ValueError('unsupported positive-K cold-sky affine domain')
    cert = {'front_slope_minus_feedback_W_m2K': 4*c['ef']*L**3-c['b'],
            'rear_slope_W_m2K': 4*c['er']*L**3,
            'rear_outward_radiation_at_air_W_m2': c['er']*(a**4-c['Br']),
            'DC_floor_factor_min': 1+c['gamma_per_K']*(U-c['reference_K']),
            'absorbed_minus_DC_min_W_m2': c['absorbed']-dc(L, c),
            'DC_min_W_m2': dc(U, c), 'faces': []}
    if not all(cert[k] > 0 for k in ('front_slope_minus_feedback_W_m2K', 'rear_slope_W_m2K',
                                     'rear_outward_radiation_at_air_W_m2', 'DC_floor_factor_min')):
        raise ValueError('endpoint theorem sufficient hypotheses failed')
    if cert['absorbed_minus_DC_min_W_m2'] < 0 or cert['DC_min_W_m2'] < 0:
        raise ValueError('electrical extraction outside absorbed source')
    for h in (Q(0), H):
        low = residual(L, L, h, c); high = residual(U, U, h, c)
        if not (min(low) > 0 and max(high) < 0):
            raise ValueError('no uniform domain face certificate')
        cert['faces'].append({'hf_W_m2K': h, 'low_low_W_m2': list(low), 'high_high_W_m2': list(high)})
    return cert


def propose(c, h, iterations):
    exact_h = h
    a = float(c['air_K']); x = y = a
    G = float(c['absorbed']); beta = float(c['beta']); gamma = float(c['gamma_per_K'])
    ref = float(c['reference_K']); H = float(c['H']); K = float(c['K']); h = float(h)
    ef, er, Bf, Br = (float(c[k]) for k in ('ef', 'er', 'Bf', 'Br'))
    for _ in range(iterations):
        fx = G-beta*(1+gamma*(x-ref))-h*(x-a)-ef*(x*x*x*x-Bf)-K*(x-y)
        fy = K*(x-y)-(H-h)*(y-a)-er*(y*y*y*y-Br)
        A = h+4*ef*x*x*x+K+beta*gamma
        C = H-h+4*er*y*y*y+K
        D = A*C-K*K
        if D <= 0:
            raise ValueError('proposal Jacobian refused')
        dx, dy = (C*fx+K*fy)/D, (K*fx+A*fy)/D
        x, y = x+dx, y+dy
        if max(abs(dx), abs(dy)) < 1e-12:
            x, y = Q.from_float(x), Q.from_float(y)
            fx, fy = residual(x, y, exact_h, c)
            A = exact_h+4*c['ef']*x**3+c['K']-c['b']
            C = c['H']-exact_h+4*c['er']*y**3+c['K']
            D = A*C-c['K']**2
            x, y = x+(C*fx+c['K']*fy)/D, y+(c['K']*fx+A*fy)/D
            return tuple(Q(round(t*2**40), 2**40) for t in (x, y))
    raise ValueError('proposal iteration budget exhausted')


def enclose(c, share, protocol):
    h = c['H']*share
    x, y = propose(c, h, protocol['maximum_newton_iterations'])
    r = Q(protocol['proposal_box_radius_K_exact'])
    box = {'front_K': [x-r, x+r], 'rear_K': [y-r, y+r]}
    if not (c['lower_K'] < x-r < x+r < c['upper_K'] and c['lower_K'] < y-r < y+r < c['upper_K']):
        raise ValueError('root box outside source domain')
    low = residual(x-r, y-r, h, c); high = residual(x+r, y+r, h, c)
    if not (min(low) > 0 and max(high) < 0 and 2*r <= Q(protocol['maximum_box_width_K_exact'])):
        raise ValueError('exact root-box certificate refused')
    return {'status': 'ENCLOSED', 'front_share': share, 'box': box,
            'DC_W_m2': [dc(x+r, c), dc(x-r, c)]}


def optimum(equilibria, c):
    left, middle, right = equilibria[0], equilibria[2], equilibria[-1]
    l, r, m = (item['box']['front_K'] for item in (left, right, middle))
    minimum = [min(l[0], r[0]), min(l[1], r[1])]
    winner = 'rear' if l[1] < r[0] else 'front' if r[1] < l[0] else 'unresolved'
    temperature_gain = [m[0]-minimum[1], m[1]-minimum[0]]
    return {'continuous_min_front_K': minimum, 'temperature_minimizing_endpoint': winner,
            'DC_maximizers': 'all_splits' if c['G'] == 0 else winner,
            'balanced_minus_min_front_K': temperature_gain,
            'max_minus_balanced_DC_W_m2': [c['b']*v for v in temperature_gain],
            'continuous_scope': 'all hf in [0,H],conditional endpoint theorem'}
