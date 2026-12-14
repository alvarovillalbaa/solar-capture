"""Exact reconstructed mean-POA response and shared-optics cooling envelope."""
from fractions import Fraction as Q
from math import isqrt, lcm

SCALE = 1000000; ROOT_SCALE = 1 << 24
PARAMETERS = ('absorptance', 'aperture_m2', 'dc_loss', 'diffuse_factor', 'efficiency', 'gamma_per_K',
              'h0_W_m2K', 'hwind_W_m2K_per_m_s', 'inverter_W', 'inverter_efficiency', 'nominal_W')


def cards(designs):
    base = next(d for d in designs if d['design_id'] == 'baseline')
    cool = next(d for d in designs if d['design_id'] == 'tilt30-opt0-cool1')
    for key in set(base)-{'design_id', 'cooling_W_m2K', 'fan_W', 'mass_kg_m2'}:
        if base[key] != cool[key]:
            raise ValueError('paired card changed: '+key)
    if not (base['tilt_deg'] == 30 and base['azimuth_deg'] == 180 and base['thermal_feedback'] is True and base['optical_domain'] == 'broadband_angular_pre_reflection'):
        raise ValueError('paired source geometry/thermal convention')
    p = {key: Q(base[key]) for key in PARAMETERS}
    p.update(q=-p['gamma_per_K'], cooling=Q(cool['cooling_W_m2K']), fan=Q(cool['fan_W']),
             base_cooling=Q(base['cooling_W_m2K']), base_fan=Q(base['fan_W']))
    p['bus'] = p['aperture_m2']*(1-p['dc_loss'])*p['inverter_efficiency']
    if not (p['base_fan'] == p['base_cooling'] == 0 and p['cooling'] > 0 and p['fan'] >= 0 and p['q'] > 0 and p['bus'] > 0):
        raise ValueError('supported paired cooling cards')
    if p['nominal_W'] != 1000*p['aperture_m2']*p['efficiency'] or base['mass_kg_m2'] > 15 or cool['mass_kg_m2'] > 15:
        raise ValueError('rating/mass source boundary')
    return p


def beta(E, p):
    return p['efficiency']*(E if E > 125 else E*E/125)


def response(E, air, h, p, fan=Q(0)):
    if not (0 <= E <= 2000 and -60 <= air <= 65 and h > 0):
        raise ValueError('reconstructed source domain')
    b = beta(E, p); D = h-p['q']*b; C = 1-p['q']*(air-25)
    if D <= 0:
        raise ValueError('unstable heat/electrical balance')
    power = b*(h*C-p['q']*p['absorptance']*E)/D
    temperature = air+(p['absorptance']*E-power)/h
    if not (-60 <= temperature <= 120 and 0 <= power <= p['absorptance']*E and 1-p['q']*(temperature-25) > 0):
        raise ValueError('temperature/electrical extraction domain')
    gross = min(p['inverter_W'], p['bus']*power); aux = fan if E > 0 else Q(0)
    return {'temperature_C': temperature, 'dc_W': power*p['aperture_m2'], 'gross_AC_W': gross, 'auxiliary_W': aux, 'net_AC_W': gross-aux}


def quantize(lo, hi=None):
    hi = lo if hi is None else hi
    return [(lo*SCALE).numerator//(lo*SCALE).denominator, -((-hi*SCALE).numerator//(-hi*SCALE).denominator)]


def monotonic(Emax, air, h, p):
    q, alpha, eta = p['q'], p['absorptance'], p['efficiency']; C = 1-q*(air-25)
    if not (C > 0 and alpha-2*eta*C > 0 and 3*alpha-4*eta*C > 0 and h-q*beta(Emax, p) > 0):
        raise ValueError('full optical-interval sufficient conditions')
    t = min(Emax, Q(125)); c = eta/125
    low = 2*h*h*C-3*h*q*alpha*t+q*q*alpha*c*t**3
    high = h*h*C-2*h*q*alpha*Emax+q*q*alpha*eta*Emax**2
    if low <= 0 or Emax > 125 and high <= 0:
        raise ValueError('full irradiance power monotonicity not proved')


def clip_root(air, h, p):
    target = p['inverter_W']/p['bus']; eta, q, alpha = p['efficiency'], p['q'], p['absorptance']; C = 1-q*(air-25)
    if response(Q(125), air, h, p)['dc_W']/p['aperture_m2'] >= target:
        raise ValueError('registered clipping root is not high-branch')
    coefficients = (eta*q*alpha, -eta*(h*C+q*target), target*h)
    den = lcm(*(v.denominator for v in coefficients)); A, B, C0 = (int(v*den) for v in coefficients)
    discr = (B*B-4*A*C0)*ROOT_SCALE**2
    if A <= 0 or discr <= 0:
        raise ValueError('clipping discriminant')
    floor_sqrt = isqrt(discr); ceil_sqrt = floor_sqrt+int(floor_sqrt**2 != discr)
    lo = (-B*ROOT_SCALE-ceil_sqrt)//(2*A)
    def poly(k):
        return A*k*k+B*k*ROOT_SCALE+C0*ROOT_SCALE**2
    hi = lo+int(poly(lo) != 0)
    if not (lo >= 0 and poly(lo) >= 0 >= poly(hi) and 2*A*hi+B*ROOT_SCALE < 0):
        raise ValueError('exact lower clipping-root certificate')
    return [lo, hi]


def envelope(beam, diffuse, ground, air, wind, p, available=True):
    if available is not True or min(beam, diffuse, ground, wind) < 0 or wind > 60 or beam+diffuse+ground > 2000:
        raise ValueError('registered POA/availability/wind boundary')
    lo = p['diffuse_factor']*(diffuse+ground); hi = lo+beam; h = p['h0_W_m2K']+p['hwind_W_m2K_per_m_s']*wind
    for coefficient in (h, h+p['cooling']):
        monotonic(hi, air, coefficient, p)
    base = [response(E, air, h, p) for E in (lo, hi)]
    cool = [response(E, air, h+p['cooling'], p, p['fan']) for E in (lo, hi)]
    output = {}
    for name, endpoints, fan in (('baseline', base, Q(0)), ('cooling', cool, p['fan'])):
        values = {key: quantize(endpoints[0][key], endpoints[1][key]) for key in ('temperature_C', 'dc_W', 'gross_AC_W', 'auxiliary_W')}
        net_lo, net_hi = endpoints[0]['net_AC_W'], endpoints[1]['net_AC_W']
        if lo == 0 < hi and fan:
            net_lo = -fan; net_hi = max(Q(0), net_hi)
        values['net_AC_W'] = quantize(net_lo, net_hi); output[name] = values
    differences = [c['gross_AC_W']-b['gross_AC_W'] for c, b in zip(cool, base)]
    lower, upper = min(differences), max(differences); root = None
    if cool[0]['gross_AC_W'] < p['inverter_W'] and p['bus']*cool[1]['dc_W']/p['aperture_m2'] > p['inverter_W']:
        root = clip_root(air, h+p['cooling'], p)
        e = max(lo, Q(root[0], ROOT_SCALE))
        upper = max(upper, p['inverter_W']-response(e, air, h, p)['gross_AC_W'])
    if hi > 0:
        lower -= p['fan']; upper -= p['fan']
        if lo == 0:
            lower = min(lower, -p['fan']); upper = max(upper, Q(0))
    controls = [quantize(c['net_AC_W']-b['net_AC_W']) for c, b in zip(cool, base)]
    output.update(effective_irradiance_W_m2_exact=[str(lo), str(hi)], paired_net_gain_W=quantize(lower, upper),
                  paired_endpoint_gain_W=controls, cooled_clipping_root_grid=root,
                  full_optical_interval_derivatives_proved=True)
    return output
