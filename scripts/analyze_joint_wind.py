"""Bounded presentation of pinned, already independently audited envelopes."""
import argparse
import csv
from fractions import Fraction as F
import hashlib
import io
from pathlib import Path
import sys
OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER / 'successors/joint-wind-envelope-v1'
OUT = OWNER / 'docs/results/2026/11-20'
sys.path.insert(0, str(STAGE))
import audit
import record
FREEZE = 'e5739d7fd94c8fdb6ac38f16995453280e7c86017586d25dad11225d7d2df338'
STUDY = '3cd1371bf1f994cf16d499f4199974b818480c0eed14fb56b812847e910b72b5'
AUDIT = 'd62fdc04ae0fecb0326f23a4ed1a195a9db1e1acbd93dff36ee5cb738d7a70e1'


def accepted():
    p = record.checked(FREEZE)
    if record.sha(STAGE / 'results/study.json') != STUDY or record.sha(STAGE / 'results/audit.json') != AUDIT:
        raise ValueError('external scientific identity differs')
    r, a = record.load(STAGE / 'results/study.json'), record.load(STAGE / 'results/audit.json')
    if r['status'] != a['status'] or r['status'] != 'PASS' or a['study_sha256'] != STUDY or a['exact_certificate_stream_sha256'] != r['exact_certificate_stream_sha256']:
        raise ValueError('accepted scientific/audit links differ')
    return p, r, a


def graph(r, p):
    errors = []
    try:
        if r['unit_roles'] != p['unit_roles'] or r['parameters'] != p['parameters'] or r['parent_report_sha256'] != record.PARENT_SHA:
            raise ValueError('source model/units/parent differ')
        manifests = record.manifests()
        if len(r['sources']) != len(manifests):
            raise ValueError('source coverage differs')
        paths = set()
        for c, (site, path, old) in zip(r['sources'], manifests, strict=True):
            expected = {'site_id': site['id'], 'POA_path': str(path.relative_to(OWNER)), 'POA_sha256': record.sha(path),
                'horizontal_path': str(old.relative_to(OWNER)), 'horizontal_sha256': record.sha(old), 'hours': 26280}
            if c != expected or c['POA_path'] in paths:
                raise ValueError('raw source graph differs')
            paths.add(c['POA_path'])
        raw = record.read_table(r['hour_table'])
        table = csv.DictReader(io.StringIO(raw.decode(), newline=''))
        if table.fieldnames != ['site_id', 'source_midpoint_UTC', 'source_Int_flag', 'status', 'lower_mean_down_C', 'constant_mean_down_C', 'constant_mean_up_C', 'upper_mean_up_C', 'width_up_K'] or sum(1 for _ in table) != 78840:
            raise ValueError('complete canonical hourly table differs')
    except ValueError as exc:
        errors.append({'code': 'joint_wind_source_table_graph_refused', 'reason': str(exc)})
    return errors


def outward(value, up=False):
    x = F(value) * 10 ** 6
    q, r = divmod(x.numerator, x.denominator)
    if up and r:
        q += 1
    return ('-' if q < 0 else '') + str(abs(q) // 10 ** 6) + '.' + str(abs(q) % 10 ** 6).zfill(6)


def csv_bytes(rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def analyze():
    p, report, _ = accepted()
    if graph(report, p):
        raise ValueError('source/table graph failed')
    groups, budgets, critical, profiles = [], [], [], []
    outward_groups = []
    for group in report['groups']:
        row = {'group': group['group'], 'hours': group['hours'], 'supported_hours': group['supported_hours'],
            'unique_mean_hours': group['hour_statuses'].get('UNIQUE_MODEL_MEAN', 0), 'nonunique_mean_hours': group['hour_statuses'].get('NONUNIQUE_MODEL_MEAN', 0),
            'outside_support_hours': group['hour_statuses'].get('OUTSIDE_DECLARED_JOINT_SUPPORT', 0)}
        displayed = {'group': group['group']}
        for key, pair in group['mean_intervals'].items():
            row[key + '_lower_exact'] = None if pair is None else pair[0]
            row[key + '_upper_exact'] = None if pair is None else pair[1]
            displayed[key] = None if pair is None else [outward(pair[0]), outward(pair[1], True)]
        for key, value in group['extrema'].items():
            row['max_' + key + '_exact'] = value['value_exact']
            row['max_' + key + '_case'] = value['case_id']
        groups.append(row)
        outward_groups.append(displayed)
        for epsilon, counts in group['budget_counts'].items():
            budgets.append({'group': group['group'], 'budget_K': epsilon, 'source_hours': group['hours'], 'supported_hours': group['supported_hours'],
                'all_profiles_within_budget': counts.get('ALL_PROFILES_WITHIN_BUDGET', 0), 'refuted_by_attained_profile': counts.get('REFUTED_BY_ATTAINED_PROFILE', 0)})
    for cert in report['critical_cases']:
        proof = cert['proof']
        identity = cert['site_id'] + ':' + cert['source_midpoint_UTC']
        low, mean, high = [F(proof[k]) for k in ['lower', 'mean_hold', 'upper']]
        critical.append({'case_id': identity, 'site_id': cert['site_id'], 'source_midpoint_UTC': cert['source_midpoint_UTC'], 'source_Int_flag': cert['source_Int_flag'],
            'incident_POA_mean_W_m2': cert['incident_POA_mean'], 'wind10m_mean_m_s': cert['wind10m_mean'], 'ambient_mean_C': cert['ambient_mean_C'],
            'lower_rise_K': str(low), 'constant_rise_K': str(mean), 'upper_rise_K': str(high), 'width_K': str(high - low),
            'lower_gap_K': str(mean - low), 'upper_gap_K': str(high - mean)})
        for bound in ['lower', 'upper']:
            for i, (weight, g, wind) in enumerate(proof[bound + '_profile']):
                profiles.append({'case_id': identity, 'bound': bound, 'atom': i, 'weight': weight, 'incident_POA_W_m2': g, 'wind10m_m_s': wind})
    tables = {'joint-wind-' + name + '.csv': rows for name, rows in [('groups', groups), ('budgets', budgets), ('critical', critical), ('profiles', profiles)]}
    payloads = {name: csv_bytes(rows) for name, rows in tables.items()}
    hourly_rows = report['counts']['source_hours']
    analysis = {'status': 'PASS', 'version': record.VERSION, 'freeze_sha256': FREEZE, 'study_sha256': STUDY, 'audit_sha256': AUDIT,
        'summary': report['counts'], 'all_source_group': report['groups'][0], 'outward_group_means_6dp': outward_groups,
        'CSV': {name: {'sha256': hashlib.sha256(payloads[name]).hexdigest(), 'bytes': len(payloads[name]), 'rows': len(rows), 'cells': sum(len(x) for x in rows)} for name, rows in tables.items()},
        'hourly_table': report['hour_table'], 'hourly_rows': hourly_rows, 'hourly_cells': 9 * hourly_rows,
        'derived_CSV_rows': sum(len(rows) for rows in tables.values()), 'derived_CSV_cells': sum(len(row) for rows in tables.values() for row in rows),
        'new_measured_dataset_acquired': False, 'physical_temperature_coverage': False, 'physical_validation': False, 'operating_authority': 'none', 'limits': p['limits']}
    return analysis, tables, payloads


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('--check', action='store_true')
    a = cli.parse_args()
    result, _, payloads = analyze()
    for name, raw in payloads.items():
        path = OUT / name
        if a.check:
            if path.read_bytes() != raw:
                raise ValueError('CSV differs:' + name)
        else:
            with path.open('xb') as stream:
                stream.write(raw)
    path = OUT / 'joint-wind-analysis.json'
    if a.check:
        if path.read_bytes() != record.encoded(result):
            raise ValueError('analysis differs')
    else:
        record.exclusive(path, result)
    print({'status': 'PASS', 'hourly_rows': result['hourly_rows'], 'derived_rows': result['derived_CSV_rows'], 'derived_cells': result['derived_CSV_cells']})


if __name__ == '__main__':
    main()
