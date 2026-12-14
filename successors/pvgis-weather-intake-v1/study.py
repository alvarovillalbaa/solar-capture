"""Offline exclusive first resource intake and byte-exact source-bound replay."""
import argparse
from collections import Counter
import time
import records
import intake


def run(protocol, requests, freeze, acquisition_sha):
    acquisition = records.load(records.HERE/'results/acquisition.json')
    if records.sha(records.HERE/'results/acquisition.json') != acquisition_sha or acquisition['freeze_sha256'] != freeze:
        raise ValueError('external acquisition binding')
    if len(acquisition['rows']) != len(requests['sites']) or acquisition['scheduled_GET_slots'] != 3 or not 0 <= acquisition['GET_attempts'] <= 3 or acquisition['automatic_retries'] != 0:
        raise ValueError('complete one-attempt acquisition schedule')
    began = time.monotonic(); rows = []; failures = []
    first, last = (int(requests['common_query'][k]) for k in ('startyear', 'endyear'))
    for source, site in zip(acquisition['rows'], requests['sites'], strict=True):
        if source['site_id'] != site['id']:
            raise ValueError('source/site order mismatch')
        try:
            if source['status'] != 'ACQUIRED' or not source['complete_body']:
                raise ValueError('source body not completely acquired: '+source.get('reason', source['status']))
            path = records.HERE/source['body']['path']
            if path.parent != records.HERE/'raw' or path.is_symlink() or records.sha(path) != source['body']['sha256']:
                raise ValueError('raw source binding/confinement')
            row = intake.summarize(records.load(path, decimal=True), site, first, last)
            row['raw_source_sha256'] = records.sha(path)
        except (KeyError, TypeError, ValueError) as exc:
            row = {'site_id': site['id'], 'status': 'RETAINED_RESOURCE_FAILURE', 'reason': str(exc)}; failures.append(row)
        rows.append(row)
        if time.monotonic()-began > protocol['phase_wall_seconds']:
            raise ValueError('300s intake phase cap')
    accepted = [r for r in rows if r['status'] == 'ACCEPTED_RESOURCE']
    return {'version': records.VERSION, 'status': 'PASS' if len(accepted) == 3 else 'INCOMPLETE', 'freeze_sha256': freeze,
            'source_binding_sha256': records.sha(records.HERE/'source-binding.json'), 'acquisition_sha256': acquisition_sha,
            'rows': rows, 'failures': failures, 'counts': {'scheduled_sites': 3, 'accepted_sites': len(accepted), 'scheduled_site_years': 9,
                'accepted_site_years': sum(len(r['years']) for r in accepted), 'accepted_hours': sum(r['all_hours']['hours'] for r in accepted),
                'accepted_months': sum(len(r['months']) for r in accepted), 'site_statuses': dict(Counter(r['status'] for r in rows))},
            'evidence_class': 'derived', 'new_primary_measurements': 0, 'empirical_PV_validation': False,
            'new_untouched_empirical_holdout': False, 'physical_module_or_cooling_calibration': False,
            'PV_model_executed_on_new_resource': False, 'annual_PV_yield_established': False, 'operating_authority': 'none'}


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('capture', 'replay'))
    parser.add_argument('--freeze-sha256', required=True); parser.add_argument('--acquisition-sha256', required=True); parser.add_argument('--study-sha256')
    args = parser.parse_args(); protocol = records.checked(args.freeze_sha256); target = records.HERE/'results/study.json'
    if args.mode == 'capture' and target.exists():
        raise ValueError('preserve first intake')
    if args.mode == 'replay' and records.sha(target) != args.study_sha256:
        raise ValueError('external study pin')
    result = run(protocol, records.load(records.HERE/'requests.json'), args.freeze_sha256, args.acquisition_sha256); records.checked(args.freeze_sha256)
    if args.mode == 'capture':
        records.write(target, result)
    elif records.encoded(result) != target.read_bytes():
        raise ValueError('byte-exact intake replay mismatch')
    print({'mode': args.mode, 'status': result['status'], 'counts': result['counts'], 'sha256': records.sha(target)})
    if result['status'] != 'PASS':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
