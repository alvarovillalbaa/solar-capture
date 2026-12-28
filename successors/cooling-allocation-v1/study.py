"""Write-once first capture and exact replay of the frozen allocation study."""
import argparse
import time
from fractions import Fraction as Q
import common
import kernel


def run(protocol, inputs, freeze):
    began = time.monotonic()
    rows = []; failures = 0
    p = kernel.constants(inputs)
    for case in kernel.cases(inputs):
        c = kernel.context(case, p)
        try:
            cert = kernel.domain(c)
        except ValueError as exc:
            cert = {'error': str(exc)}
            failures += 1
        equilibria = []
        for value in inputs['front_convection_fractions_exact']:
            share = Q(value)
            try:
                if 'error' in cert:
                    raise ValueError('domain certificate failed')
                record = kernel.enclose(c, share, protocol)
            except ValueError as exc:
                record = {'status': 'FAILED', 'front_share': share, 'error': str(exc)}
                failures += 1
            equilibria.append(record)
        result = kernel.optimum(equilibria, c) if all(e['status'] == 'ENCLOSED' for e in equilibria) else None
        rows.append({'case': case, 'domain': cert, 'equilibria': equilibria, 'optimum': result})
        if time.monotonic()-began > protocol['phase_wall_seconds']:
            raise ValueError('180s phase cap')
    return {'version': common.VERSION, 'freeze_sha256': freeze,
            'source_binding_sha256': common.sha(common.HERE/'source-binding.json'),
            'status': 'PASS' if failures == 0 else 'FAIL',
            'counts': {'cases': len(rows), 'scheduled_equilibria': sum(len(r['equilibria']) for r in rows),
                       'enclosed_equilibria': sum(e['status'] == 'ENCLOSED' for r in rows for e in r['equilibria']),
                       'failed_certificates': failures},
            'rows': rows, 'physical_validation': False, 'new_measurements': 0,
            'annual_yield': False, 'calibrated_proxy_nodes': False, 'cooling_hardware_feasibility': False,
            'operating_authority': 'none', 'continuous_optimum_conditional_on_reference_argument': True,
            'source_trajectories_replayed': False}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=('capture', 'replay'))
    parser.add_argument('--freeze-sha256', required=True)
    parser.add_argument('--study-sha256')
    args = parser.parse_args()
    protocol = common.checked(args.freeze_sha256)
    path = common.HERE/'results/study.json'
    if args.mode == 'capture' and path.exists():
        raise ValueError('preserve first result')
    if args.mode == 'replay' and common.sha(path) != args.study_sha256:
        raise ValueError('external study mismatch')
    result = run(protocol, common.load(common.HERE/'inputs.json'), args.freeze_sha256)
    if args.mode == 'capture':
        common.write(path, result)
    elif common.encoded(result) != path.read_bytes():
        raise ValueError('exact replay mismatch')
    print({'mode': args.mode, 'status': result['status'], 'counts': result['counts'], 'sha256': common.sha(path)})
    if result['status'] != 'PASS':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
