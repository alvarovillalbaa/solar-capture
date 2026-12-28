"""Complete continuous site histories, with exclusive first outcomes."""
import argparse
from collections import Counter
import hashlib
import time
import chron_records as record
import chron_model as model


def execute(pin, protocol, progress):
    parent, manifests, roots = record.upstream()
    legacy = record.module('record', record.PARENT/'record.py')
    source = record.module('_chronology_source', record.PARENT/'source.py')
    old = record.module('_chronology_cards', record.PARENT/'model.py')
    exact = old.cards(legacy.load(record.OWNER/'configs/designs.json', decimal=True))
    assert {k: str(v) for k, v in exact.items()} == parent['model_cards_exact']
    p = {k: float(v) for k, v in exact.items()}
    histories, sources, counts = [], [], Counter()
    offset = 0
    began = time.monotonic()
    for site, path, prior in manifests:
        weather = list(source.windows(path.read_bytes(), prior.read_bytes(), site))
        local_roots = roots[offset:offset+len(weather)]
        offset += len(weather)
        counts['source_hours'] += len(weather)
        sources.append({'site_id': site['id'], 'POA_sha256': record.sha(path), 'horizontal_sha256': record.sha(prior), 'hours': len(weather)})
        for endpoint in protocol['optical_endpoints']:
            for kind in protocol['profiles']:
                forcing, fingerprint = [], hashlib.sha256()
                for (start, stamp, values, metadata), certificate in zip(weather, local_roots, strict=True):
                    holds, h = model.profile(values, certificate, endpoint, kind, exact)
                    fingerprint.update(record.encoded([stamp, holds]))
                    forcing.append((start, float(values[3]), float(h), [(float(e), float(d)) for e, d in holds]))
                for capacity in protocol['heat_capacity_J_m2K']:
                    for arm in ['baseline', 'cooling']:
                        states = [-60.0, float(weather[0][2][3]), 120.0]
                        months, current, group = [], None, None
                        for start, air, h, holds in forcing:
                            progress.update(site_id=site['id'], endpoint=endpoint, profile=kind, capacity=capacity, arm=arm, time=start.isoformat())
                            key = (start.year, start.month)
                            if key != current:
                                if group is not None:
                                    months.append({'year': current[0], 'month': current[1], **group.result()})
                                current = key
                                group = model.Group(states, capacity, p['aperture_m2'])
                            for E, duration in holds:
                                on = arm == 'cooling' and E > 0
                                states, energies = model.hold(states, E, duration, air, h+(p['cooling'] if on else 0), capacity, p, p['fan'] if on else 0)
                                group.push(states, energies)
                                counts['analytic_holds'] += 1
                            group.hours += 1
                            counts['paired_arm_hours'] += 1
                        months.append({'year': current[0], 'month': current[1], **group.result()})
                        years = [{'year': y, **model.merge([g for g in months if g['year'] == y], capacity, p['aperture_m2'])} for y in [2021, 2022, 2023]]
                        histories.append({'site_id': site['id'], 'optical_endpoint': endpoint, 'profile': kind,
                            'heat_capacity_J_m2K': capacity, 'arm': arm, 'forcing_sha256': fingerprint.hexdigest(),
                            'months': months, 'years': years, 'total': model.merge(months, capacity, p['aperture_m2'])})
                        counts['continuous_histories'] += 1
                        assert time.monotonic()-began < protocol['phase_wall_seconds'], 'primary phase cap'
                print({'site': site['id'], 'endpoint': endpoint, 'profile': kind}, flush=True)
    assert offset == counts['source_hours'] == 78840 and len(histories) == 108
    return {'status': 'PASS', 'version': record.VERSION, 'freeze_sha256': pin,
        'source_binding_sha256': record.sha(record.HERE/'source-binding.json'), 'sources': sources,
        'counts': dict(counts), 'model_cards_exact': parent['model_cards_exact'], 'histories': histories,
        'units': {'energy': 'J', 'temperature': 'degree Celsius', 'heat_capacity': 'J/m2/K', 'effective_irradiance': 'W/m2'},
        'initial_roles': ['cold_endpoint', 'nominal_ambient', 'hot_endpoint'], 'limits': protocol['limits'],
        'physical_validation': False, 'new_measurements': 0, 'operating_authority': 'none'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['capture', 'replay'])
    parser.add_argument('--freeze-sha256', required=True)
    parser.add_argument('--study-sha256')
    args = parser.parse_args()
    p = record.checked(args.freeze_sha256)
    target, progress = record.HERE/'results/study.json', {}
    try:
        if args.mode == 'replay':
            assert record.sha(target) == args.study_sha256
        result = execute(args.freeze_sha256, p, progress)
        record.checked(args.freeze_sha256)
        if args.mode == 'capture':
            record.write(target, result)
        else:
            assert target.read_bytes() == record.encoded(result), 'exact primary replay'
        print({'status': 'PASS', 'sha256': record.sha(target), 'counts': result['counts']})
    except Exception as error:
        failure = record.HERE/('results/first-failure-primary-'+args.mode+'.json')
        if not failure.exists():
            record.write(failure, {'status': 'FAIL', 'type': type(error).__name__, 'reason': str(error), 'progress': progress})
        raise


if __name__ == '__main__':
    main()
