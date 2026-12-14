"""Independent quartic/Horner certificates and Decimal80 equilibrium roots.

Only strict I/O is shared. No primary physics or solver module is imported.
"""
import argparse
from decimal import Decimal as D, localcontext
from fractions import Fraction as Q
import time
import common


def require(condition, message):
    if not condition:
        raise ValueError(message)


def polynomial(coefficients, x):
    result = 0
    for coefficient in reversed(coefficients):
        result = result*x+coefficient
    return result


def setup(case, inputs):
    v = {k: Q.from_float(x) for k, x in inputs['primitive_binary64_literals'].items()}
    a = v['air_K']; s = a-case['sky_below_air_K']; w = Q(inputs['front_sky_view_exact'])
    g = Q(case['G_W_m2']); k = Q(case['K_W_m2K']); H = Q(case['H_W_m2K'])
    q = v['efficiency']*(g if g > 125 else v['low_irradiance_factor']*g**2)
    ef = v['emissivity_front']*v['sigma_W_m2K4']; er = v['emissivity_back']*v['sigma_W_m2K4']
    bf = w*s**4+(1-w)*a**4; br = (1-w)*s**4+w*a**4
    return {'a': a, 's': s, 'L': v['lower_K'], 'U': v['upper_K'], 'q': q,
            'b': -q*v['gamma_per_K'], 'k': k, 'H': H, 'ef': ef, 'er': er, 'bf': bf, 'br': br,
            'gamma': v['gamma_per_K'], 'ref': v['reference_K'], 'abs': v['absorptance']*g}


def polynomials(z, h):
    front = [z['abs']-z['q']*(1-z['gamma']*z['ref'])+h*z['a']+z['ef']*z['bf'],
             z['b']-h-z['k'], Q(0), Q(0), -z['ef']]
    rear = [(z['H']-h)*z['a']+z['er']*z['br'], -(z['H']-h+z['k']), Q(0), Q(0), -z['er']]
    return front, rear


def powers(x, z):
    return z['q']*(1-z['gamma']*z['ref'])-z['b']*x


def face_values(z, h, x, y):
    front, rear = polynomials(z, h)
    return [polynomial(front, x)+z['k']*y, polynomial(rear, y)+z['k']*x]


def domain_certificate(z):
    require(0 < z['L'] < z['s'] < z['a'] < z['U'] and z['k'] > 0 and z['H'] > 0 and z['gamma'] < 0,
            'unsupported independent domain')
    cert = {'front_slope_minus_feedback_W_m2K': 4*z['ef']*z['L']**3-z['b'],
            'rear_slope_W_m2K': 4*z['er']*z['L']**3,
            'rear_outward_radiation_at_air_W_m2': z['er']*(z['a']**4-z['br']),
            'DC_floor_factor_min': 1+z['gamma']*(z['U']-z['ref']),
            'absorbed_minus_DC_min_W_m2': z['abs']-powers(z['L'], z),
            'DC_min_W_m2': powers(z['U'], z), 'faces': []}
    require(all(cert[k] > 0 for k in ('front_slope_minus_feedback_W_m2K', 'rear_slope_W_m2K',
                                     'rear_outward_radiation_at_air_W_m2', 'DC_floor_factor_min')),
            'independent endpoint hypotheses refused')
    require(cert['absorbed_minus_DC_min_W_m2'] >= 0 and cert['DC_min_W_m2'] >= 0, 'independent DC source admission')
    for h in (Q(0), z['H']):
        low = face_values(z, h, z['L'], z['L']); high = face_values(z, h, z['U'], z['U'])
        require(min(low) > 0 and max(high) < 0, 'independent full-domain face failure')
        cert['faces'].append({'hf_W_m2K': h, 'low_low_W_m2': low, 'high_high_W_m2': high})
    return cert


def decimal_root(z, h):
    with localcontext() as ctx:
        ctx.prec = 80
        def dec(q):
            return D(q.numerator)/D(q.denominator)
        k, H, a, b, hf = map(dec, (z['k'], z['H'], z['a'], z['b'], h))
        front, rear = ([dec(q) for q in coefficients] for coefficients in polynomials(z, h))
        x, y = a, a
        for _ in range(80):
            f = polynomial(front, x)+k*y; r = polynomial(rear, y)+k*x
            # Solve the signed residual Jacobian directly, separately from primary M.
            j11 = -hf-k+b-4*dec(z['ef'])*x**3
            j22 = -(H-hf)-k-4*dec(z['er'])*y**3
            determinant = j11*j22-k*k
            dx = (f*j22-k*r)/determinant; dy = (r*j11-k*f)/determinant
            x, y = x-dx, y-dy
            if max(abs(dx), abs(dy)) < D('1e-65'):
                return Q(x), Q(y)
        raise ValueError('Decimal80 root budget exhausted')


def check_box(equilibrium, share, z, protocol, decimal=True):
    require(set(equilibrium) == {'status', 'front_share', 'box', 'DC_W_m2'}, 'equilibrium fields')
    require(equilibrium['status'] == 'ENCLOSED' and equilibrium['front_share'] == share, 'equilibrium identity')
    box = equilibrium['box']; require(set(box) == {'front_K', 'rear_K'}, 'box fields')
    r = Q(protocol['proposal_box_radius_K_exact']); width = Q(protocol['maximum_box_width_K_exact'])
    for values in box.values():
        require(len(values) == 2 and all(type(v) is Q for v in values), 'exact rational temperature pair')
        require(z['L'] < values[0] < values[1] < z['U'] and values[1]-values[0] == 2*r <= width, 'box width/domain')
        require(((values[0]+values[1])/2*2**40).denominator == 1, 'proposal grid')
    x, y = box['front_K'], box['rear_K']; h = share*z['H']
    require(min(face_values(z, h, x[0], y[0])) > 0 and max(face_values(z, h, x[1], y[1])) < 0, 'quartic box face failure')
    require(equilibrium['DC_W_m2'] == [powers(x[1], z), powers(x[0], z)], 'DC interval changed')
    if decimal:
        dx, dy = decimal_root(z, h)
        require(x[0] < dx < x[1] and y[0] < dy < y[1], 'Decimal80 root outside exact box')


def endpoint_result(equilibria, z, G):
    left = equilibria[0]['box']['front_K']; right = equilibria[-1]['box']['front_K']; half = equilibria[2]['box']['front_K']
    enclosure = [min(left[0], right[0]), min(left[1], right[1])]
    endpoint = 'front' if right[1] < left[0] else 'rear' if left[1] < right[0] else 'unresolved'
    difference = [half[0]-enclosure[1], half[1]-enclosure[0]]
    return {'continuous_min_front_K': enclosure, 'temperature_minimizing_endpoint': endpoint,
            'DC_maximizers': 'all_splits' if G == 0 else endpoint,
            'balanced_minus_min_front_K': difference,
            'max_minus_balanced_DC_W_m2': [z['b']*difference[0], z['b']*difference[1]],
            'continuous_scope': 'all hf in [0,H],conditional endpoint theorem'}


def verify(report, protocol, inputs, freeze, study_sha):
    began = time.monotonic()
    fixed = {'version': common.VERSION, 'freeze_sha256': freeze,
             'source_binding_sha256': common.sha(common.HERE/'source-binding.json'), 'status': 'PASS',
             'physical_validation': False, 'new_measurements': 0, 'annual_yield': False,
             'calibrated_proxy_nodes': False, 'cooling_hardware_feasibility': False,
             'operating_authority': 'none', 'continuous_optimum_conditional_on_reference_argument': True,
             'source_trajectories_replayed': False}
    require(set(report) == set(fixed)|{'rows', 'counts'}, 'report fields')
    for key, value in fixed.items():
        require(type(report[key]) is type(value) and report[key] == value, 'report metadata: '+key)
    expected = []
    for G in inputs['irradiance_W_m2']:
        for s in inputs['sky_below_air_K']:
            for k in inputs['internal_conductance_W_m2K']:
                for H in inputs['combined_convection_W_m2K']:
                    expected.append({'id': f'G{G:04d}-S{s:02d}-K{k:03d}-H{H:02d}',
                                     'G_W_m2': G, 'sky_below_air_K': s, 'K_W_m2K': k, 'H_W_m2K': H})
    shares = list(map(Q, inputs['front_convection_fractions_exact']))
    require(shares == [Q(0), Q(1, 4), Q(1, 2), Q(3, 4), Q(1)], 'registered diagnostic splits')
    require(len(report['rows']) == len(expected) == protocol['cases'], 'all cases retained')
    n = 0; winners = {'front': 0, 'rear': 0, 'unresolved': 0}; night = 0; margins = []
    for row, case in zip(report['rows'], expected, strict=True):
        require(set(row) == {'case', 'domain', 'equilibria', 'optimum'} and row['case'] == case, 'case identity/order')
        z = setup(case, inputs); cert = domain_certificate(z)
        require(row['domain'] == cert, 'domain certificate changed')
        margins.append(cert['front_slope_minus_feedback_W_m2K'])
        require(len(row['equilibria']) == len(shares) == protocol['splits_per_case'], 'all allocations retained')
        for equilibrium, share in zip(row['equilibria'], shares, strict=True):
            check_box(equilibrium, share, z, protocol); n += 1
        result = endpoint_result(row['equilibria'], z, case['G_W_m2'])
        require(row['optimum'] == result, 'endpoint optimum/contrast changed')
        winners[result['temperature_minimizing_endpoint']] += 1
        if case['G_W_m2'] == 0:
            require(result['DC_maximizers'] == 'all_splits' and result['max_minus_balanced_DC_W_m2'] == [0, 0], 'night zero DC')
            night += 1
        if time.monotonic()-began > protocol['phase_wall_seconds']:
            raise ValueError('independent180s phase cap')
    counts = {'cases': len(expected), 'scheduled_equilibria': n, 'enclosed_equilibria': n, 'failed_certificates': 0}
    require(report['counts'] == counts and n == protocol['scheduled_equilibria'], 'summary counts changed')
    return {'version': common.VERSION, 'freeze_sha256': freeze, 'study_sha256': study_sha, 'status': 'PASS',
            'counts': {'domain_certificates': len(expected), 'continuous_endpoint_certificates': len(expected),
                       'quartic_box_certificates': n, 'Decimal80_roots_inside_boxes': n,
                       'DC_interval_certificates': n, 'night_all_splits_zero_DC': night},
            'temperature_endpoint_counts': winners, 'minimum_uniform_front_slope_margin_W_m2K': min(margins),
            'primary_physics_modules_imported': False, 'shared_written_equations': True,
            'formal_proof_assistant': False, 'physical_validation': False, 'operating_authority': 'none'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=('capture', 'replay'))
    parser.add_argument('--freeze-sha256', required=True)
    parser.add_argument('--study-sha256', required=True)
    parser.add_argument('--audit-sha256')
    args = parser.parse_args()
    protocol = common.checked(args.freeze_sha256)
    study = common.HERE/'results/study.json'; path = common.HERE/'results/audit.json'
    require(common.sha(study) == args.study_sha256, 'external study mismatch')
    require(args.mode != 'capture' or not path.exists(), 'preserve first audit')
    if args.mode == 'replay':
        require(common.sha(path) == args.audit_sha256, 'external audit mismatch')
    result = verify(common.load(study), protocol, common.load(common.HERE/'inputs.json'), args.freeze_sha256, args.study_sha256)
    if args.mode == 'capture':
        common.write(path, result)
    else:
        require(common.encoded(result) == path.read_bytes(), 'audit exact replay mismatch')
    print({'mode': args.mode, 'status': result['status'], 'counts': result['counts'], 'sha256': common.sha(path)})


if __name__ == '__main__':
    main()
