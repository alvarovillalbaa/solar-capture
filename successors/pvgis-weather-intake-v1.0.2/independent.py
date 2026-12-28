"""Independent exact-token publisher projection and inherited integer audit."""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
import sys
import time
from urllib.parse import parse_qs, urlsplit
import common

spec = importlib.util.spec_from_file_location('_pvgis_original_integer_audit', common.CORE/'audit.py')
old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)


def serialize(value):
    if type(value) is old.Lexeme:
        return str(value)
    if isinstance(value, dict):
        return '{'+','.join(json.dumps(k)+':'+serialize(v) for k, v in value.items())+'}'
    if isinstance(value, list):
        return '['+','.join(serialize(v) for v in value)+']'
    return json.dumps(value, allow_nan=False)


def summarize(raw, site, first, last, counts):
    doc = old.parse(raw); hourly = doc['meta']['outputs']['hourly']; variables = hourly['variables']
    old.need(doc['inputs']['meteo_data']['radiation_db'] == 'PVGIS-ERA5' and hourly['timestamp'] == 'hourly averages', 'independent supported publisher projection')
    supplied = 'time' in variables
    old.need(not supplied or variables['time'].get('units') == 'UTC', 'independent contrary timezone')
    variables['time'] = {'units': 'UTC'}
    for row in doc['outputs']['hourly']:
        numerator, denominator = old.rational(row['Int'])
        old.need(numerator == 0 or numerator == denominator, 'independent exact reconstruction flag')
        row['Int'] = old.Lexeme('0' if numerator == 0 else '1'); counts['publisher_numeric_flags'] += 1
    result = old.summarize(serialize(doc).encode(), site, first, last, counts)
    result['metadata']['time_units_basis'] = 'response_metadata_UTC' if supplied else 'official_JRC_hourly_documentation_not_response_field'
    result['metadata']['Int_numeric_serialization'] = 'exact_numeric_0_or_1;integral_decimal_permitted'
    result['raw_source_sha256'] = hashlib.sha256(raw).hexdigest(); result['source_projection_version'] = common.VERSION
    return result


def verify(report, pin, acquisition_sha, study_sha):
    protocol = common.checked(pin); began = time.monotonic(); counts = Counter()
    metadata = {'version': common.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'core_freeze_sha256': common.CORE_FREEZE,
                'acquisition_sha256': acquisition_sha, 'failures': [], 'parent_incomplete_acquisition_and_intake_preserved': True,
                'inherited_raw_sources_not_refetched': 2, 'evidence_class': 'derived', 'new_primary_measurements': 0,
                'empirical_PV_validation': False, 'new_untouched_empirical_holdout': False, 'physical_module_or_cooling_calibration': False,
                'PV_model_executed_on_new_resource': False, 'annual_PV_yield_established': False, 'operating_authority': 'none'}
    old.need(set(report) == set(metadata)|{'rows', 'counts'}, 'complete corrected report fields')
    for key, value in metadata.items():
        old.need(type(report[key]) is type(value) and report[key] == value, 'corrected metadata: '+key)
    path = common.HERE/'results/acquisition.json'; old.need(common.sha(path) == acquisition_sha, 'corrected acquisition pin')
    acquisition = common.load(path); requests = common.load(common.CORE/'requests.json')
    old.need(acquisition['status'] == 'PASS' and acquisition['freeze_sha256'] == pin and acquisition['cumulative_task_GET_attempts'] == 4 and acquisition['automatic_retries'] == 0, 'corrected acquisition lineage')
    old.need(len(acquisition['rows']) == len(report['rows']) == 3, 'complete corrected site schedule')
    for supplied, source, site in zip(report['rows'], acquisition['rows'], requests['sites'], strict=True):
        old.need(supplied['site_id'] == source['site_id'] == site['id'] and source['status'] == 'ACQUIRED' and source['complete_body'], 'corrected site identity')
        url = urlsplit(source['url']); target = urlsplit(requests['endpoint']); query = dict(requests['common_query'], lat=site['latitude_exact'], lon=site['longitude_exact'])
        old.need((url.scheme, url.netloc, url.path) == (target.scheme, target.netloc, target.path) and parse_qs(url.query) == {k: [v] for k, v in query.items()}, 'corrected exact source URL')
        path = common.OWNER/source['body']['path']; old.need(path.resolve().is_relative_to(common.OWNER) and not path.is_symlink(), 'corrected source confinement')
        raw = path.read_bytes(); old.need(hashlib.sha256(raw).hexdigest() == source['body']['sha256'] and len(raw) == source['body']['bytes'] <= 4194304, 'corrected raw bytes')
        old.need(summarize(raw, site, 2021, 2023, counts) == supplied, 'corrected complete resource reconstruction')
        old.need(time.monotonic()-began < protocol['phase_wall_seconds'], '300s corrected independent phase')
    old.need(report['counts'] == {'scheduled_sites': 3, 'accepted_sites': 3, 'scheduled_site_years': 9, 'accepted_site_years': 9,
                                 'accepted_hours': 78840, 'accepted_months': 108}, 'corrected complete counts')
    old.need(not {'bridge', 'intake', 'study', 'acquire'}.intersection(sys.modules), 'corrected primary imports')
    return {'version': common.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'acquisition_sha256': acquisition_sha,
            'study_sha256': study_sha, 'counts': dict(counts), 'primary_projection_intake_or_acquisition_imported': False,
            'shared_publisher_semantics_and_normalization_rule': True, 'source_decimal_lexemes_and_scaled_integer_arithmetic': True,
            'network_calls': 0, 'empirical_PV_validation': False, 'new_primary_measurements': 0, 'operating_authority': 'none'}


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('mode', choices=('capture', 'replay')); p.add_argument('--freeze-sha256', required=True)
    p.add_argument('--acquisition-sha256', required=True); p.add_argument('--study-sha256', required=True); p.add_argument('--audit-sha256'); a = p.parse_args()
    path = common.HERE/'results/audit.json'; source = common.HERE/'results/study.json'
    old.need(common.sha(source) == a.study_sha256, 'corrected external study pin'); old.need(a.mode != 'capture' or not path.exists(), 'preserve corrected audit')
    if a.mode == 'replay':
        old.need(common.sha(path) == a.audit_sha256, 'corrected external audit pin')
    result = verify(common.load(source), a.freeze_sha256, a.acquisition_sha256, a.study_sha256)
    if a.mode == 'capture':
        common.write(path, result)
    else:
        old.need(common.encoded(result) == path.read_bytes(), 'byte-exact corrected audit')
    print({'mode': a.mode, 'status': result['status'], 'counts': result['counts'], 'sha256': common.sha(path)})
