"""Corrected exclusive intake;all old failed slots remain separate evidence."""
import argparse
import time
import common
import bridge


def run(pin, acquisition_sha):
    protocol = common.checked(pin); path = common.HERE/'results/acquisition.json'
    if common.sha(path) != acquisition_sha:
        raise ValueError('external recovery acquisition pin')
    source = common.load(path); requests = common.load(common.CORE/'requests.json'); rows = []; failures = []; began = time.monotonic()
    if source['status'] != 'PASS' or len(source['rows']) != 3 or source['cumulative_task_GET_attempts'] != 4:
        raise ValueError('complete recovery/source schedule')
    for entry, site in zip(source['rows'], requests['sites'], strict=True):
        try:
            if entry['site_id'] != site['id'] or entry['status'] != 'ACQUIRED':
                raise ValueError('source identity/acquisition')
            path = common.OWNER/entry['body']['path']
            if not path.resolve().is_relative_to(common.OWNER) or path.is_symlink() or common.sha(path) != entry['body']['sha256']:
                raise ValueError('bound raw source')
            rows.append(bridge.summarize(path.read_bytes(), site, 2021, 2023))
        except (KeyError, ValueError, TypeError) as exc:
            failed = {'site_id': site['id'], 'status': 'RETAINED_RESOURCE_FAILURE', 'reason': str(exc)}; failures.append(failed); rows.append(failed)
        if time.monotonic()-began > protocol['phase_wall_seconds']:
            raise ValueError('300s corrected intake phase')
    accepted = [r for r in rows if r['status'] == 'ACCEPTED_RESOURCE']
    return {'version': common.VERSION, 'status': 'PASS' if not failures else 'INCOMPLETE', 'freeze_sha256': pin, 'core_freeze_sha256': common.CORE_FREEZE,
            'acquisition_sha256': acquisition_sha, 'rows': rows, 'failures': failures,
            'counts': {'scheduled_sites': 3, 'accepted_sites': len(accepted), 'scheduled_site_years': 9, 'accepted_site_years': sum(len(r['years']) for r in accepted),
                       'accepted_hours': sum(r['all_hours']['hours'] for r in accepted), 'accepted_months': sum(len(r['months']) for r in accepted)},
            'parent_incomplete_acquisition_and_intake_preserved': True, 'inherited_raw_sources_not_refetched': 2,
            'evidence_class': 'derived', 'new_primary_measurements': 0, 'empirical_PV_validation': False, 'new_untouched_empirical_holdout': False,
            'physical_module_or_cooling_calibration': False, 'PV_model_executed_on_new_resource': False, 'annual_PV_yield_established': False, 'operating_authority': 'none'}


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('mode', choices=('capture', 'replay')); p.add_argument('--freeze-sha256', required=True)
    p.add_argument('--acquisition-sha256', required=True); p.add_argument('--study-sha256'); a = p.parse_args(); path = common.HERE/'results/study.json'
    if a.mode == 'capture' and path.exists():
        raise ValueError('preserve first corrected capture')
    if a.mode == 'replay' and common.sha(path) != a.study_sha256:
        raise ValueError('external corrected study pin')
    result = run(a.freeze_sha256, a.acquisition_sha256)
    if a.mode == 'capture':
        common.write(path, result)
    elif common.encoded(result) != path.read_bytes():
        raise ValueError('byte-exact corrected replay')
    print({'mode': a.mode, 'status': result['status'], 'counts': result['counts'], 'sha256': common.sha(path)})
    if result['status'] != 'PASS':
        raise SystemExit(1)
