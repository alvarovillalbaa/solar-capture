"""Every inherited source hour; no uncompressed source or certificate copies."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from fractions import Fraction as F
import kernel
import record
import source
from summaries import Group


def build(p, pin):
    groups, sources, counts, branch_counts = {}, [], Counter(), Counter()
    digest = hashlib.sha256()
    stream = io.StringIO(newline='')
    writer = None
    for site, path, horizontal in record.manifests():
        hours = 0
        for row in source.windows(site, path, horizontal):
            cert = kernel.certificate(row, p['parameters'])
            digest.update(record.encoded(cert))
            csvrow = kernel.csv_row(cert)
            if writer is None:
                writer = csv.DictWriter(stream, list(csvrow))
                writer.writeheader()
            writer.writerow(csvrow)
            counts[cert['status']] += 1
            counts['source_hours'] += 1
            if cert['proof']:
                for key in ['lower_branch', 'upper_branch']:
                    branch_counts[cert['proof'][key]] += 1
            keys = ['ALL', site['id'], site['id'] + ':' + str(row['year']), site['id'] + ':' + str(row['year']) + '-' + str(row['month']).zfill(2)]
            for key in keys:
                if key not in groups:
                    groups[key] = Group(key)
                groups[key].push(cert)
            hours += 1
        sources.append({'site_id': site['id'], 'POA_path': str(path.relative_to(record.OWNER)), 'POA_sha256': record.sha(path),
            'horizontal_path': str(horizontal.relative_to(record.OWNER)), 'horizontal_sha256': record.sha(horizontal), 'hours': hours})
        print(json.dumps({'completed_site': site['id'], 'hours': hours}), flush=True)
    critical = {}
    for group in groups.values():
        for _, identity, cert in group.extrema.values():
            critical[identity] = cert
    if counts['source_hours'] != 78840 or len(groups) != 121:
        raise ValueError('complete registered source/group matrix differs')
    report = {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'parent_report_sha256': record.PARENT_SHA,
        'source_review_sha256': record.sha(record.HERE / 'source-review.json'), 'sources': sources, 'parameters': p['parameters'], 'unit_roles': p['unit_roles'],
        'counts': dict(counts), 'branch_counts': dict(branch_counts), 'groups': [groups[k].result() for k in sorted(groups)],
        'critical_cases': [critical[k] for k in sorted(critical)], 'exact_certificate_stream_sha256': digest.hexdigest(),
        'sharp_model_mean_formulas_and_attaining_profiles': True, 'physical_temperature_coverage': False, 'actual_subhourly_weather_reconstructed': False,
        'finite_capacity_or_radiative_model_enclosed': False, 'new_measurements': 0, 'physical_validation': False,
        'native_or_consumer_admission': False, 'operating_authority': 'none', 'formal_proof_checker': False, 'limits': p['limits']}
    return report, stream.getvalue().encode()


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256')
    a = cli.parse_args()
    p = record.checked(a.freeze_sha256)
    path = record.HERE / 'results/study.json'
    if a.mode == 'capture':
        record.exclusive(record.HERE / 'results/first-study-attempt.json', {'freeze_sha256': a.freeze_sha256, 'preserve_on_failure': True})
    elif record.sha(path) != a.study_sha256:
        raise ValueError('external study differs')
    result, raw = build(p, a.freeze_sha256)
    result['hour_table'] = record.table(raw, a.mode)
    if a.mode == 'capture':
        record.exclusive(path, result)
    elif path.read_bytes() != record.encoded(result):
        raise ValueError('exact joint-wind replay differs')
    print(json.dumps({'status': 'PASS', 'study_sha256': record.sha(path), 'counts': result['counts']}))


if __name__ == '__main__':
    main()
