"""Complete-report refusals and public-resource FND artifact/dataset envelopes."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent; OWNER = Path(__file__).resolve().parents[4]; STAGE = OWNER/'successors/pvgis-weather-intake-v1.0.2'
sys.path.insert(0, str(STAGE)); import common; import independent
from analyze_pvgis_intake import FREEZE, ACQUISITION, STUDY, AUDIT


def save_or_check(name, value, check):
    if check:
        assert (OUT/name).read_bytes() == common.encoded(value), name
    else:
        common.write(OUT/name, value)


def negative(check):
    common.checked(FREEZE); report = common.load(STAGE/'results/study.json'); checks = []
    def variant(name, change):
        forged = deepcopy(report); change(forged)
        try:
            independent.verify(forged, FREEZE, ACQUISITION, STUDY)
        except ValueError as exc:
            checks.append({'mutation': name, 'rejected': True, 'reason': str(exc)})
        else:
            raise AssertionError('forged resource report accepted: '+name)
    variant('site_removed', lambda r: r['rows'].pop())
    variant('freeze_forged', lambda r: r.__setitem__('freeze_sha256', '0'*64))
    variant('acquisition_forged', lambda r: r.__setitem__('acquisition_sha256', '0'*64))
    variant('empirical_validation_promoted', lambda r: r.__setitem__('empirical_PV_validation', True))
    variant('PV_execution_promoted', lambda r: r.__setitem__('PV_model_executed_on_new_resource', True))
    variant('measurements_invented', lambda r: r.__setitem__('new_primary_measurements', 1))
    variant('source_hash_changed', lambda r: r['rows'][0].__setitem__('raw_source_sha256', '0'*64))
    variant('annual_resource_changed', lambda r: r['rows'][0]['years'][0].__setitem__('global_horizontal_Wh_m2_exact', '0'))
    variant('calendar_hours_changed', lambda r: r['rows'][0]['years'][0].__setitem__('hours', 8759))
    variant('normalized_window_digest_changed', lambda r: r['rows'][0]['all_hours'].__setitem__('normalized_window_sha256', '0'*64))
    variant('UTC_origin_misrepresented', lambda r: r['rows'][0]['metadata'].__setitem__('time_units_basis', 'response_metadata_UTC'))
    variant('legacy_simulation_admitted', lambda r: r['rows'][0].__setitem__('legacy_simulation_admission', 'ACCEPTED'))
    assert not {'bridge', 'intake', 'study', 'acquire'}.intersection(sys.modules)
    save_or_check('pvgis-intake-negative-reports.json', {'status': 'PASS', 'complete_report_tamper_rejections': len(checks), 'checks': checks,
                  'source_sha256': common.sha(Path(__file__)), 'primary_projection_or_intake_imported': False,
                  'scope': 'Twelve specific complete-report corruptions checked against source-bound independent reconstruction;not exhaustive or empirical validation.'}, check)
    print({'status': 'PASS', 'complete_report_tamper_rejections': len(checks)})


def contracts(check):
    common.checked(FREEZE); sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
    from research_contracts import validate, verify_payloads
    acquisition = common.load(STAGE/'results/acquisition.json'); report = common.load(STAGE/'results/study.json'); envelopes = []; controls = []
    limitations = ['PVGIS5.3/ERA5 reanalysis-derived horizontal radiation/weather,not measured PV or module/cooling calibration. No electrical yield or design comparison is calculated.',
                   'UTC hourly means centred atHH:30 are converted to explicit one-hour windows using documented publisher semantics. Missing time-variable metadata is explicitly documentation-derived;numeric integral reconstruction flags preserve exact values.',
                   'Original incomplete acquisition/intake and one DNSfailure remain. The separately registered Madrid recovery is a fourth cumulative GET;two successful sources are reused without refetch/copy. Corrected intake is not independent confirmation.',
                   'All acquired site-years are exposed resource intake,not a protected empirical holdout or independent climate-population replication. Reconstruction flag0 does not establish measured weather truth.',
                   'DNI,solar azimuth and interval radiative geometry are not invented. Legacy PV-model admission stays refused. Raw source bytes remain authoritative;schema projection is in memory only.',
                   'Publisher-specific usage permission and acknowledgment are recorded;no SPDX or public-domain status inferred. FND validates structure/raw integrity,not physics. No new primary measurement,physical validation,hardware or operating authority.']
    items = [('freeze', STAGE/'freeze.json'), ('requests', common.CORE/'requests.json'), ('acquisition', STAGE/'results/acquisition.json'),
             ('study', STAGE/'results/study.json'), ('audit', STAGE/'results/audit.json'), ('analysis', OUT/'pvgis-intake-analysis.json')]
    items += [('raw-'+row['site_id'], OWNER/row['body']['path']) for row in acquisition['rows']]
    artifacts = {}
    for role, path in items:
        name = 'pvgis-intake-'+role+'.artifact.json'; created = common.load(OUT/name)['provenance']['created_at'] if check else datetime.now(timezone.utc).isoformat()
        obj = {'schema_version': '0.1.0', 'artifact_id': 'EN-01:PVGIS:1.0.2:'+role, 'artifact_type': 'PVGISResource'+role.title(),
               'project_id': 'EN-01', 'producer_version': 'sha256:'+FREEZE, 'evidence_class': 'derived', 'payload_path': str(path.relative_to(OWNER)),
               'payload_sha256': common.sha(path), 'payload_schema': 'PVGIS5.3-seriescalc-JSON' if role.startswith('raw-') else 'en01/pvgis-weather-intake/'+role+'/1.0.2',
               'units': {'radiation': 'W/m2', 'resource_irradiation': 'Wh/m2', 'air_temperature': 'degree Celsius', 'wind10m': 'm/s', 'time': 'UTC'},
               'provenance': {'created_at': created, 'producer_revision': 'sha256:'+FREEZE,
                              'source_refs': ['urn:sha256:'+FREEZE, 'urn:sha256:'+ACQUISITION, 'urn:sha256:'+STUDY, 'urn:sha256:'+AUDIT],
                              'parent_artifact_ids': [] if role == 'freeze' else ['EN-01:PVGIS:1.0.2:freeze']}, 'limitations': limitations}
        assert not validate(obj, 'artifact', root=OWNER) and not verify_payloads(obj, root=OWNER)
        save_or_check(name, obj, check); artifacts[role] = obj
        envelopes.append({'role': role, 'kind': 'artifact', 'path': name, 'sha256': common.sha(OUT/name)})
        for key, value in [('payload_sha256', '0'*64), ('payload_path', '../escape.json'), ('schema_version', '99')]:
            forged = deepcopy(obj); forged[key] = value; errors = validate(forged, 'artifact', root=OWNER)+verify_payloads(forged, root=OWNER)
            assert errors; controls.append({'role': role, 'mutation': key, 'rejected': True, 'errors': errors})
    for raw, site in zip(acquisition['rows'], report['rows'], strict=True):
        key = raw['site_id']; name = 'pvgis-intake-'+key+'.dataset.json'; artifact = artifacts['raw-'+key]
        source_rows = common.load(OWNER/raw['body']['path'])['outputs']['hourly']
        groups = [{'name': 'exposed-'+str(year), 'record_ids': [key+':'+r['time'] for r in source_rows if r['time'].startswith(str(year))]} for year in (2021, 2022, 2023)]
        obj = {'schema_version': '0.1.0', 'dataset_id': 'EN-01:PVGIS:1.0.2:'+key, 'project_id': 'EN-01',
               'payload': {'artifact_id': artifact['artifact_id'], 'sha256': artifact['payload_sha256'], 'hash_scope': 'payload', 'locator': artifact['payload_path']},
               'source_url': raw['url'], 'source_version': 'PVGIS5.3-seriescalc;PVGIS-ERA5;exact raw SHA256 '+raw['body']['sha256'],
               'accessed_on': raw.get('recorded_at', raw.get('requested_at'))[:10], 'evidence_class': 'derived',
               'rights': {'status': 'permission_confirmed', 'basis': 'PVGIS publisher usage conditions: https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/general-information/usage-conditions-data-protection_en . Attribution:Photovoltaic Geographic Information System (PVGIS) of the European Commission Joint Research Centre.',
                          'allowed_uses': ['local research', 'derived resource summaries', 'redistribution with publisher acknowledgment'], 'redistribution': 'allowed'},
               'sensitivity': 'public_nonpersonal', 'row_count': len(source_rows), 'splits': groups,
               'split_policy': {'grouping_key': 'site_id plus UTC calendar year;hour identifiers retain source centre timestamp',
                                'time_policy': 'ERA5 hourly means HH:30 mapped to explicit UTC windows;no gaps,imputation or TMY',
                                'deduplication_policy': 'Unique site/source-centre IDs;calendar completeness and strict order verified. Geographic/year groups not assumed independent.',
                                'holdout_access_policy': 'All acquired site-years exposed during intake;no protected empirical holdout.'},
               'parent_dataset_ids': [], 'limitations': limitations}
        assert not validate(obj, 'dataset', root=OWNER), validate(obj, 'dataset', root=OWNER)
        assert not verify_payloads(obj, root=OWNER)
        assert sum(len(g['record_ids']) for g in groups) == obj['row_count'] == site['all_hours']['hours'] == 26280
        save_or_check(name, obj, check); envelopes.append({'role': key, 'kind': 'dataset', 'path': name, 'sha256': common.sha(OUT/name)})
        for mutation in ('payload_hash', 'rights_enum', 'schema_version'):
            forged = deepcopy(obj)
            if mutation == 'payload_hash':
                forged['payload']['sha256'] = '0'*64
            elif mutation == 'rights_enum':
                forged['rights']['status'] = 'verified'
            else:
                forged['schema_version'] = '99'
            errors = validate(forged, 'dataset', root=OWNER)+verify_payloads(forged, root=OWNER)
            assert errors; controls.append({'role': key, 'mutation': mutation, 'rejected': True, 'errors': errors})
    save_or_check('pvgis-intake-fnd.json', {'status': 'PASS', 'envelopes': envelopes, 'tamper_rejections': len(controls), 'checks': controls,
                  'dataset_hour_identifiers': 78840, 'FND_source_changed': False, 'empirical_PV_validation': False}, check)
    print({'status': 'PASS', 'envelopes': len(envelopes), 'tamper_rejections': len(controls), 'dataset_hour_identifiers': 78840})


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('mode', choices=('negative', 'contracts')); p.add_argument('--check', action='store_true'); args = p.parse_args()
    if args.mode == 'negative':
        negative(args.check)
    else:
        contracts(args.check)
