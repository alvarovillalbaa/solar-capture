"""Independent conditional-wind primals and whole-rectangle polynomial duals."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timedelta, timezone
from fractions import Fraction as Q
from functools import lru_cache
import hashlib
import io
import json
import record
from summaries import Group


def need(ok, why):
    if not ok:
        raise ValueError(why)


class NumberToken(str):
    pass


def raw_document(raw):
    def unique(items):
        result = {}
        for k, v in items:
            need(k not in result, 'duplicate source key')
            result[k] = v
        return result
    return json.loads(raw, parse_int=NumberToken, parse_float=NumberToken, object_pairs_hook=unique,
        parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def number(x):
    need(isinstance(x, NumberToken), 'literal numeric source token required')
    return Q(x)


def windows(site, path, horizontal):
    doc, old = raw_document(path.read_bytes()), raw_document(horizontal.read_bytes())
    location, meteo = doc['inputs']['location'], doc['inputs']['meteo_data']
    mounting = doc['inputs']['mounting_system']['fixed']
    need(number(location['latitude']) == Q(site['latitude_exact']) and number(location['longitude']) == Q(site['longitude_exact']), 'audit location echo')
    need(meteo['radiation_db'] == 'PVGIS-ERA5' and meteo['use_horizon'] is False and number(meteo['year_min']) <= 2021 <= 2023 <= number(meteo['year_max']), 'audit resource scope')
    need(number(mounting['slope']['value']) == 30 and number(mounting['azimuth']['value']) == 0 and mounting['slope']['optimal'] is False and mounting['azimuth']['optimal'] is False, 'audit incident-POA geometry')
    meta = doc['meta']['outputs']['hourly']
    need(meta['timestamp'] == 'hourly averages', 'audit mean semantics')
    expected = {'Gb(i)': 'W/m2', 'Gd(i)': 'W/m2', 'Gr(i)': 'W/m2', 'T2m': 'degree Celsius', 'WS10m': 'm/s'}
    need(all(meta['variables'][k]['units'] == v for k, v in expected.items()), 'audit source units')
    need('time' not in meta['variables'] or meta['variables']['time'].get('units') == 'UTC', 'audit source timezone')
    rows, prior = doc['outputs']['hourly'], old['outputs']['hourly']
    need(len(rows) == len(prior) == 26280, 'audit complete calendar')
    for i, (row, previous) in enumerate(zip(rows, prior, strict=True)):
        start = datetime(2021, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=3600 * i)
        expected_time = (start + timedelta(seconds=1800)).strftime('%Y%m%d:%H%M')
        need(row['time'] == previous['time'] == expected_time and 'P' not in row, 'audit source clock or modeled PVfield')
        need(all(number(row[k]) == number(previous[k]) for k in ['T2m', 'WS10m', 'H_sun', 'Int']), 'audit horizontal weather lineage')
        g = sum(number(row[k]) for k in ['Gb(i)', 'Gd(i)', 'Gr(i)'])
        wind, air, flag = number(row['WS10m']), number(row['T2m']), number(row['Int'])
        need(all(number(row[k]) >= 0 for k in ['Gb(i)', 'Gd(i)', 'Gr(i)']) and wind >= 0 and flag in [0, 1], 'audit raw domain')
        yield {'site_id': site['id'], 'source_midpoint_UTC': expected_time, 'year': start.year, 'month': start.month,
            'source_Int_flag': int(flag), 'incident_POA_mean': g, 'wind10m_mean': wind, 'ambient_mean_C': air}


def strings(obj):
    if isinstance(obj, Q):
        return str(obj)
    if isinstance(obj, list):
        return [strings(v) for v in obj]
    if isinstance(obj, dict):
        return {k: strings(v) for k, v in obj.items()}
    return obj


def quadratic_nonnegative(coefficients, maximum):
    c, b, a = coefficients
    values = [c, c + b * maximum + a * maximum * maximum]
    if a:
        vertex = -b / (2 * a)
        if 0 < vertex < maximum:
            values.append(c + b * vertex + a * vertex * vertex)
    return min(values) >= 0


def validate_certificate(cert, parameters):
    a, b, M, V = [Q(parameters[k]) for k in ['U0', 'U1', 'maximum_POA', 'maximum_wind10m']]
    g, w = Q(cert['incident_POA_mean']), Q(cert['wind10m_mean'])
    if cert['proof'] is None:
        need(cert['status'] == 'OUTSIDE_DECLARED_JOINT_SUPPORT' and not (0 <= g <= M and 0 <= w <= V), 'audit false unsupported state')
        return
    need(cert['status'] == 'SHARP_ATTAINED_MODEL_MEAN_BOUNDS' and 0 <= g <= M and 0 <= w <= V, 'audit admitted support')
    proof = cert['proof']
    low, mean, high = [Q(proof[k]) for k in ['lower', 'mean_hold', 'upper']]
    need(0 <= low <= mean <= high and mean == g / (a + b * w), 'audit constant/profile order')
    for kind, value, sign in [('lower', low, -1), ('upper', high, 1)]:
        A, B, C = map(Q, proof[kind + '_dual'])
        need(A * g + B * w + C == value, 'audit dual expectation')
        for x in [Q(0), M]:
            # sign*(dual*(a+bv)-x) is the globally required nonnegative gap.
            polynomial = [sign * ((A * x + C) * a - x), sign * ((A * x + C) * b + B * a), sign * B * b]
            need(quadratic_nonnegative(polynomial, V), 'audit global dual gap negative')
        profile = [[Q(x) for x in row] for row in proof[kind + '_profile']]
        need(len(profile) <= 3 and all(z > 0 and 0 <= x <= M and 0 <= v <= V for z, x, v in profile), 'audit primal atom support')
        need(sum(z for z, _, _ in profile) == 1 and sum(z * x for z, x, _ in profile) == g and sum(z * v for z, _, v in profile) == w, 'audit primal means')
        need(sum(z * x / (a + b * v) for z, x, v in profile) == value, 'audit primal/dual attainment')


def solve(row, parameters):
    a, b, M, V = [Q(parameters[k]) for k in ['U0', 'U1', 'maximum_POA', 'maximum_wind10m']]
    g, w = row['incident_POA_mean'], row['wind10m_mean']
    cert = {k: row[k] for k in ['site_id', 'source_midpoint_UTC', 'year', 'month', 'source_Int_flag']}
    cert.update(incident_POA_mean=str(g), wind10m_mean=str(w), ambient_mean_C=str(row['ambient_mean_C']))
    if not (0 <= g <= M and 0 <= w <= V):
        return {**cert, 'status': 'OUTSIDE_DECLARED_JOINT_SUPPORT', 'proof': None}
    if not g:
        proof = {'lower': Q(0), 'mean_hold': Q(0), 'upper': Q(0), 'lower_dual': [Q(0), Q(0), Q(0)],
            'upper_dual': [1 / a, Q(0), Q(0)], 'lower_profile': [[Q(1), Q(0), w]], 'upper_profile': [[Q(1), Q(0), w]],
            'lower_branch': 'ZERO_IRRADIANCE', 'upper_branch': 'ZERO_IRRADIANCE'}
    else:
        active = g / M
        inactive = 1 - active
        tmax = min(V, w / active)
        tmin = max(Q(0), (w - inactive * V) / active)
        lower = g / (a + b * tmax)
        upper = g * ((1 - tmin / V) / a + (tmin / V) / (a + b * V))
        lp = [[active, M, tmax], [inactive, Q(0), (w - active * tmax) / inactive if inactive else Q(0)]]
        up = [[active * (1 - tmin / V), M, Q(0)], [active * tmin / V, M, V],
            [inactive, Q(0), (w - active * tmin) / inactive if inactive else Q(0)]]
        tangent = w <= active * V
        D = a + b * tmax
        minor = [(a + 2 * b * tmax) / D ** 2, -M * b / D ** 2, Q(0)] if tangent else [1 / (a + b * V), Q(0), Q(0)]
        outwind = tmin == 0
        chord = b / (a * (a + b * V))
        major = [1 / a, Q(0), Q(0)] if outwind else [1 / (a + b * V), -chord * M, chord * M * V]
        proof = {'lower': lower, 'mean_hold': g / (a + b * w), 'upper': upper, 'lower_dual': minor, 'upper_dual': major,
            'lower_profile': [point for point in lp if point[0]], 'upper_profile': [point for point in up if point[0]],
            'lower_branch': 'TANGENT_ON_ACTIVE_IRRADIANCE' if tangent else 'MAXIMUM_ACTIVE_WIND',
            'upper_branch': 'ALL_WIND_OUTSIDE_ACTIVE_IRRADIANCE' if outwind else 'ENDPOINT_WIND_MIXTURE'}
    result = {**cert, 'status': 'SHARP_ATTAINED_MODEL_MEAN_BOUNDS', 'proof': strings(proof)}
    validate_certificate(result, parameters)
    return result


def round_text(value, up=False):
    value = Q(value)
    scale = 10 ** 6
    quotient, remainder = divmod(value.numerator * scale, value.denominator)
    if up and remainder:
        quotient += 1
    return ('-' if quotient < 0 else '') + str(abs(quotient) // scale) + '.' + str(abs(quotient) % scale).zfill(6)


def csv_row(cert):
    row = {k: cert[k] for k in ['site_id', 'source_midpoint_UTC', 'source_Int_flag', 'status']}
    row.update(lower_mean_down_C=None, constant_mean_down_C=None, constant_mean_up_C=None, upper_mean_up_C=None, width_up_K=None)
    if cert['proof']:
        air = Q(cert['ambient_mean_C'])
        low, mean, high = [Q(cert['proof'][k]) for k in ['lower', 'mean_hold', 'upper']]
        row.update(lower_mean_down_C=round_text(air + low), constant_mean_down_C=round_text(air + mean),
            constant_mean_up_C=round_text(air + mean, True), upper_mean_up_C=round_text(air + high, True), width_up_K=round_text(high - low, True))
    return row


@lru_cache(maxsize=1)
def rebuild(pin):
    p = record.checked(pin)
    groups, counts, branches, sources = {}, Counter(), Counter(), []
    digest = hashlib.sha256()
    stream = io.StringIO(newline='')
    writer = None
    for site, path, horizontal in record.manifests():
        hours = 0
        for row in windows(site, path, horizontal):
            cert = solve(row, p['parameters'])
            digest.update(record.encoded(cert))
            output = csv_row(cert)
            if writer is None:
                writer = csv.DictWriter(stream, list(output))
                writer.writeheader()
            writer.writerow(output)
            counts['source_hours'] += 1
            counts[cert['status']] += 1
            if cert['proof']:
                branches.update(cert['proof'][k] for k in ['lower_branch', 'upper_branch'])
            for key in ['ALL', site['id'], site['id'] + ':' + str(row['year']), site['id'] + ':' + str(row['year']) + '-' + str(row['month']).zfill(2)]:
                if key not in groups:
                    groups[key] = Group(key)
                groups[key].push(cert)
            hours += 1
        sources.append({'site_id': site['id'], 'POA_path': str(path.relative_to(record.OWNER)), 'POA_sha256': record.sha(path),
            'horizontal_path': str(horizontal.relative_to(record.OWNER)), 'horizontal_sha256': record.sha(horizontal), 'hours': hours})
    critical = {}
    for group in groups.values():
        for _, identity, cert in group.extrema.values():
            critical[identity] = cert
    raw = stream.getvalue().encode()
    path = record.HERE / 'results/hours.csv.gz'
    binding = {'path': 'results/hours.csv.gz', 'canonical_sha256': hashlib.sha256(raw).hexdigest(), 'canonical_bytes': len(raw), 'gzip_sha256': record.sha(path), 'gzip_bytes': path.stat().st_size}
    expected = {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'parent_report_sha256': record.PARENT_SHA,
        'source_review_sha256': record.sha(record.HERE / 'source-review.json'), 'sources': sources, 'parameters': p['parameters'], 'unit_roles': p['unit_roles'],
        'counts': dict(counts), 'branch_counts': dict(branches), 'groups': [groups[k].result() for k in sorted(groups)],
        'critical_cases': [critical[k] for k in sorted(critical)], 'exact_certificate_stream_sha256': digest.hexdigest(),
        'sharp_model_mean_formulas_and_attaining_profiles': True, 'physical_temperature_coverage': False, 'actual_subhourly_weather_reconstructed': False,
        'finite_capacity_or_radiative_model_enclosed': False, 'new_measurements': 0, 'physical_validation': False,
        'native_or_consumer_admission': False, 'operating_authority': 'none', 'formal_proof_checker': False, 'limits': p['limits'], 'hour_table': binding}
    return expected, raw


def verify(report, pin, study_sha, table_override=None):
    record.checked(pin)
    expected, raw = rebuild(pin)
    need(report == expected, 'complete source/envelope/group/certificate report differs')
    actual = record.read_table(report['hour_table']) if table_override is None else table_override
    need(actual == raw, 'complete hourly table differs')
    return {'status': 'PASS', 'version': record.VERSION, 'freeze_sha256': pin, 'study_sha256': study_sha,
        'source_hours_rebuilt': 78840, 'global_quadratic_duals_checked': 2 * expected['counts'].get('SHARP_ATTAINED_MODEL_MEAN_BOUNDS', 0),
        'primal_profiles_checked': 2 * expected['counts'].get('SHARP_ATTAINED_MODEL_MEAN_BOUNDS', 0), 'summary_groups': len(expected['groups']),
        'critical_certificates': len(expected['critical_cases']), 'exact_certificate_stream_sha256': expected['exact_certificate_stream_sha256'],
        'hour_table_canonical_sha256': expected['hour_table']['canonical_sha256'], 'primary_model_or_source_imported': False,
        'pure_frozen_reconstruction_memoized_within_process': True, 'shared_IO_Fraction_manifests_theory_integer_summary_bookkeeping': True,
        'formal_proof_checker': False, 'physical_validation': False}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256', required=True)
    cli.add_argument('--audit-sha256')
    a = cli.parse_args()
    path = record.HERE / 'results/study.json'
    need(record.sha(path) == a.study_sha256, 'external study hash differs')
    if a.mode == 'capture':
        record.exclusive(record.HERE / 'results/first-audit-attempt.json', {'study_sha256': a.study_sha256, 'preserve_on_failure': True})
    result = verify(record.load(path), a.freeze_sha256, a.study_sha256)
    out = record.HERE / 'results/audit.json'
    if a.mode == 'capture':
        record.exclusive(out, result)
    else:
        need(record.sha(out) == a.audit_sha256 and out.read_bytes() == record.encoded(result), 'audit exact replay differs')
    print(json.dumps({'status': 'PASS', 'audit_sha256': record.sha(out), 'source_hours': 78840}))


if __name__ == '__main__':
    main()
