"""Independent integer-pair2x2balance and polynomial-bisection arithmetic."""
import json
from math import gcd, lcm


class Token(str):
    pass


def need(value, reason):
    if not value:
        raise ValueError(reason)


def parse(raw):
    def pairs(items):
        result = {}
        for k, v in items:
            need(k not in result, 'duplicate source JSON key'); result[k] = v
        return result
    return json.loads(raw, parse_int=Token, parse_float=Token, object_pairs_hook=pairs,
                      parse_constant=lambda s: (_ for _ in ()).throw(ValueError('nonfinite source JSON')))


class R:
    __slots__ = ('n', 'd')
    def __init__(self, n=0, d=1):
        if isinstance(n, R):
            self.n, self.d = n.n, n.d; return
        if type(n) is Token:
            s = str(n).lower(); mantissa, exponent = s.split('e') if 'e' in s else (s, '0')
            whole, part = mantissa.split('.') if '.' in mantissa else (mantissa, '')
            n, power = int(whole+part), len(part)-int(exponent)
            n, d = (n, 10**power) if power >= 0 else (n*10**(-power), 1)
        need(type(n) is int and type(d) is int and d != 0, 'integer rational pair')
        if d < 0:
            n, d = -n, -d
        g = gcd(n, d); self.n, self.d = n//g, d//g
    def __add__(self, other):
        other = R(other); return R(self.n*other.d+other.n*self.d, self.d*other.d)
    __radd__ = __add__
    def __neg__(self):
        return R(-self.n, self.d)
    def __sub__(self, other):
        return self+-R(other)
    def __rsub__(self, other):
        return R(other)+-self
    def __mul__(self, other):
        other = R(other); return R(self.n*other.n, self.d*other.d)
    __rmul__ = __mul__
    def __truediv__(self, other):
        other = R(other); return R(self.n*other.d, self.d*other.n)
    def __rtruediv__(self, other):
        return R(other)/self
    def __pow__(self, power):
        return R(self.n**power, self.d**power)
    def __lt__(self, other):
        other = R(other); return self.n*other.d < other.n*self.d
    def __le__(self, other):
        other = R(other); return self.n*other.d <= other.n*self.d
    def __gt__(self, other):
        return R(other) < self
    def __ge__(self, other):
        return R(other) <= self
    def __eq__(self, other):
        if not isinstance(other, (R, int, Token)):
            return False
        other = R(other); return self.n == other.n and self.d == other.d
    def __str__(self):
        return str(self.n) if self.d == 1 else str(self.n)+'/'+str(self.d)


def cards(designs):
    a = next(x for x in designs if x['design_id'] == 'baseline'); b = next(x for x in designs if x['design_id'] == 'tilt30-opt0-cool1')
    for key in set(a)-{'design_id', 'cooling_W_m2K', 'fan_W', 'mass_kg_m2'}:
        need(a[key] == b[key], 'independent paired card identity')
    need(R(a['tilt_deg']) == 30 and R(a['azimuth_deg']) == 180 and a['thermal_feedback'] is True and a['optical_domain'] == 'broadband_angular_pre_reflection', 'independent source convention')
    p = {k: R(a[k]) for k in ('absorptance', 'aperture_m2', 'dc_loss', 'diffuse_factor', 'efficiency', 'gamma_per_K', 'h0_W_m2K', 'hwind_W_m2K_per_m_s', 'inverter_W', 'inverter_efficiency', 'nominal_W')}
    p.update(q=-p['gamma_per_K'], cooling=R(b['cooling_W_m2K']), fan=R(b['fan_W']), base_cooling=R(a['cooling_W_m2K']), base_fan=R(a['fan_W']))
    p['bus'] = p['aperture_m2']*(1-p['dc_loss'])*p['inverter_efficiency']
    need(p['base_fan'] == p['base_cooling'] == 0 and p['cooling'] > 0 and p['fan'] >= 0 and p['q'] > 0 and p['bus'] > 0, 'independent paired family')
    need(p['nominal_W'] == 1000*p['aperture_m2']*p['efficiency'] and R(a['mass_kg_m2']) <= 15 and R(b['mass_kg_m2']) <= 15, 'independent rating/mass')
    return p


def light(E, p):
    return p['efficiency']*E if E > 125 else p['efficiency']*E*E/125


def solve(E, air, h, p, fan, counts):
    need(0 <= E <= 2000 and -60 <= air <= 65 and h > 0, 'independent reconstructed input domain')
    beta = light(E, p)
    A, B, C, D = h, R(1), p['q']*beta, R(1)
    rhs1, rhs2 = p['absorptance']*E+h*air, beta*(1+25*p['q'])
    determinant = A*D-B*C; need(determinant > 0, 'independent positive2x2determinant')
    T = (rhs1*D-B*rhs2)/determinant; P = (A*rhs2-C*rhs1)/determinant
    need(A*T+B*P == rhs1 and C*T+D*P == rhs2, 'independent exact2x2residuals')
    need(-60 <= T <= 120 and 0 <= P <= p['absorptance']*E and 1-p['q']*(T-25) > 0, 'independent temperature/extraction domain')
    gross = min(p['inverter_W'], p['bus']*P); aux = fan if E > 0 else R(0)
    counts['exact_linear_balance_equations'] += 2; counts['independent_equilibria'] += 1
    return {'temperature_C': T, 'dc_W': P*p['aperture_m2'], 'gross_AC_W': gross, 'auxiliary_W': aux, 'net_AC_W': gross-aux}


def bound(lo, hi=None):
    hi = lo if hi is None else hi
    a, b = lo*1000000, hi*1000000
    return [a.n//a.d, -((-b.n)//b.d)]


def conditions(top, air, h, p):
    q, alpha, eta = p['q'], p['absorptance'], p['efficiency']; C = 1-q*(air-25)
    need(C > 0 and alpha > 2*eta*C and 3*alpha > 4*eta*C and h > q*light(top, p), 'independent sufficient interval signs')
    e = min(top, R(125)); low = (q*q*alpha*eta/125*e*e-3*h*q*alpha)*e+2*h*h*C
    high = (q*q*alpha*eta*top-2*h*q*alpha)*top+h*h*C
    need(low > 0 and (top <= 125 or high > 0), 'independent Horner derivative signs')


def clipping(air, h, top, p, counts):
    target = p['inverter_W']/p['bus']; eta, q, alpha = p['efficiency'], p['q'], p['absorptance']; C = 1-q*(air-25)
    need(solve(R(125), air, h, p, R(0), counts)['dc_W']/p['aperture_m2'] < target, 'independent high-branch clipping scope')
    a, b, c = eta*q*alpha, -eta*(h*C+q*target), target*h
    den = lcm(a.d, b.d, c.d); A, B, C0 = a.n*(den//a.d), b.n*(den//b.d), c.n*(den//c.d)
    scale = 2**24; left = 125*scale; t = top*scale; right = -((-t.n)//t.d)
    def evaluate(k):
        return (A*k+B*scale)*k+C0*scale*scale
    need(evaluate(left) > 0 and evaluate(right) <= 0 and 2*A*right+B*scale < 0, 'independent polynomial initial root bracket')
    while right-left > 1:
        midpoint = (left+right)//2
        if evaluate(midpoint) >= 0:
            left = midpoint
        else:
            right = midpoint
        counts['integer_clipping_bisections'] += 1
    if evaluate(left) == 0:
        right = left
    elif evaluate(right) == 0:
        left = right
    need(evaluate(left) >= 0 >= evaluate(right) and right-left <= 1, 'independent exact clipping root signs')
    counts['interior_clipping_root_brackets'] += 1
    return [left, right]


def envelope(beam, diffuse, ground, air, wind, p, counts, available=True):
    need(available is True and min(beam, diffuse, ground, wind) >= 0 and wind <= 60 and beam+diffuse+ground <= 2000, 'independent registered POAboundary')
    lower, upper = p['diffuse_factor']*(diffuse+ground), beam+p['diffuse_factor']*(diffuse+ground)
    h0 = p['h0_W_m2K']+p['hwind_W_m2K_per_m_s']*wind
    for h in (h0, h0+p['cooling']):
        conditions(upper, air, h, p)
    before = [solve(E, air, h0, p, R(0), counts) for E in (lower, upper)]
    after = [solve(E, air, h0+p['cooling'], p, p['fan'], counts) for E in (lower, upper)]
    answer = {}
    for label, values, fan in (('baseline', before, R(0)), ('cooling', after, p['fan'])):
        answer[label] = {key: bound(values[0][key], values[1][key]) for key in ('temperature_C', 'dc_W', 'gross_AC_W', 'auxiliary_W')}
        a, b = values[0]['net_AC_W'], values[1]['net_AC_W']
        if lower == 0 < upper and fan > 0:
            a, b = -fan, max(R(0), b)
        answer[label]['net_AC_W'] = bound(a, b)
    differences = [after[i]['gross_AC_W']-before[i]['gross_AC_W'] for i in (0, 1)]; minimum, maximum = min(differences), max(differences); root = None
    if after[0]['gross_AC_W'] < p['inverter_W'] < p['bus']*after[1]['dc_W']/p['aperture_m2']:
        root = clipping(air, h0+p['cooling'], upper, p, counts)
        e = max(lower, R(root[0], 2**24)); peak = p['inverter_W']-solve(e, air, h0, p, R(0), counts)['gross_AC_W']; maximum = max(maximum, peak)
    if upper > 0:
        minimum, maximum = minimum-p['fan'], maximum-p['fan']
        if lower == 0:
            minimum, maximum = min(minimum, -p['fan']), max(maximum, R(0))
    answer.update(effective_irradiance_W_m2_exact=[str(lower), str(upper)], paired_net_gain_W=bound(minimum, maximum),
                  paired_endpoint_gain_W=[bound(after[i]['net_AC_W']-before[i]['net_AC_W']) for i in (0, 1)],
                  cooled_clipping_root_grid=root, full_optical_interval_derivatives_proved=True)
    return answer
