"""Complete report refusals and source-bound FND envelopes for conditional POA."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent; OWNER = Path(__file__).resolve().parents[4]; STAGE = OWNER/'successors/poa-mean-bridge-v1'
sys.path.insert(0, str(STAGE)); import record; import audit
from analyze_poa_bridge_v1_0_1 import FREEZE, ACQUISITION, STUDY, AUDIT


def save(name, value, check):
    if check: assert (OUT/name).read_bytes() == record.encoded(value), name
    else: record.write(OUT/name, value)


def negative(check):
    record.checked(FREEZE); report = record.load(STAGE/'results/study.json'); checks = []
    def variant(name, change):
        forged = deepcopy(report); change(forged)
        try: audit.verify(forged, FREEZE, ACQUISITION, STUDY)
        except ValueError as exc: checks.append({'mutation': name, 'rejected': True, 'reason': str(exc)})
        else: raise AssertionError('forged POA report accepted: '+name)
    variant('site_removed', lambda r: r['sites'].pop())
    variant('freeze_forged', lambda r: r.__setitem__('freeze_sha256', '0'*64))
    variant('acquisition_forged', lambda r: r.__setitem__('acquisition_sha256', '0'*64))
    variant('empirical_validation_promoted', lambda r: r.__setitem__('empirical_PV_validation', True))
    variant('actual_subhourly_bounds_promoted', lambda r: r.__setitem__('actual_subhourly_electricity_enclosed', True))
    variant('physical_cooling_fit_promoted', lambda r: r.__setitem__('physical_cooling_parameters_identified', True))
    variant('source_card_efficiency_changed', lambda r: r['model_cards_exact'].__setitem__('efficiency', '21/100'))
    variant('POA_source_hash_changed', lambda r: r['sites'][0].__setitem__('raw_POA_sha256', '0'*64))
    variant('parent_weather_hash_changed', lambda r: r['sites'][0].__setitem__('parent_horizontal_sha256', '0'*64))
    variant('paired_annual_gain_changed', lambda r: r['sites'][0]['years'][0].__setitem__('paired_gain_microWh', [0, 0]))
    variant('hourly_certificate_digest_changed', lambda r: r['sites'][0]['total'].__setitem__('certificate_sha256', '0'*64))
    variant('clipping_interior_count_changed', lambda r: r['counts'].__setitem__('interior_clipping_peak_hours', 0))
    assert not {'model', 'source', 'study'}.intersection(sys.modules)
    save('poa-bridge-negative-reports.json', {'status': 'PASS', 'complete_report_tamper_rejections': len(checks), 'checks': checks,
         'source_sha256': record.sha(Path(__file__)), 'primary_model_source_or_study_imported': False,
         'scope': 'Twelve specified corruptions of the complete source-bound report;not exhaustive,formal or physical validation.'}, check)
    print({'status': 'PASS', 'complete_report_tamper_rejections': len(checks)})


def contracts(check):
    record.checked(FREEZE); sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
    from research_contracts import validate, verify_payloads
    acq = record.load(STAGE/'results/acquisition.json'); report = record.load(STAGE/'results/study.json'); envelopes = []; controls = []; artifacts = {}
    limitations = [
        'PVGIS5.3/ERA5already-transposed30degree-south hourly radiation/weather;reanalysis-derived forcing,not measured PV or an untouched empirical holdout. Same weather lineage as the exposed horizontal parent.',
        'Conditional zero-order-held hourly-mean reconstruction with exact-decimal invented source cards;not an enclosure of actual subhourly electricity,weather error,physical parameter uncertainty or calibrated annual PVyield.',
        'Shared hourly beam response in[0,1]is a relaxed optical set,not a distribution or attainable annual extrema for one module. Diffuse/ground factor0.95applied once;no fabricated DNI/solar azimuth or second transposition.',
        'Steady source heat extraction uses potential DCbefore inverter clipping. Cooling adds12W/m2/Kand15Wfan;no physical fan/cooling fit,heat-path identification,cost or hardware feasibility is established.',
        'Paired gain retains inverter-clipping interior extrema,negative fan imports and fan discontinuity. Integer microbounds rounded outward;independent integer-pair2x2and root-bisection replay shares written source semantics/model equations.',
        'All site-years exposed;three sites and three years per site do not establish independent climate-population replication. Publisher permission requires PVGIS/JRC acknowledgment;no inferred SPDX/public domain. FNDvalidates structure/raw integrity,not physics. No operating authority.'
    ]
    items = [('freeze', STAGE/'freeze.json'), ('requests', STAGE/'requests.json'), ('acquisition', STAGE/'results/acquisition.json'),
             ('study', STAGE/'results/study.json'), ('audit', STAGE/'results/audit.json'), ('analysis', OUT/'poa-bridge-analysis-v1.0.1.json')]
    items += [('raw-'+r['site_id'], STAGE/r['body']['path']) for r in acq['rows']]
    for role, path in items:
        name = 'poa-bridge-'+role+'.artifact.json'; created = record.load(OUT/name)['provenance']['created_at'] if check else datetime.now(timezone.utc).isoformat()
        obj = {'schema_version': '0.1.0', 'artifact_id': 'EN-01:POA:1.0.0:'+role, 'artifact_type': 'ConditionalPOA'+role.title(),
               'project_id': 'EN-01', 'producer_version': 'sha256:'+FREEZE, 'evidence_class': 'derived',
               'payload_path': str(path.relative_to(OWNER)), 'payload_sha256': record.sha(path),
               'payload_schema': 'PVGIS5.3-seriescalc-JSON' if role.startswith('raw-') else 'en01/poa-mean-bridge/'+role+'/1.0.0',
               'units': {'radiation': 'W/m2', 'temperature': 'degree Celsius', 'wind10m': 'm/s', 'power': 'W', 'energy': 'microWh', 'time': 'UTC'},
               'provenance': {'created_at': created, 'producer_revision': 'sha256:'+FREEZE,
                              'source_refs': ['urn:sha256:'+p for p in (FREEZE, ACQUISITION, STUDY, AUDIT)],
                              'parent_artifact_ids': [] if role == 'freeze' else ['EN-01:POA:1.0.0:freeze']}, 'limitations': limitations}
        assert not validate(obj, 'artifact', root=OWNER) and not verify_payloads(obj, root=OWNER)
        save(name, obj, check); artifacts[role] = obj; envelopes.append({'role': role, 'kind': 'artifact', 'path': name, 'sha256': record.sha(OUT/name)})
        for key, value in [('payload_sha256', '0'*64), ('payload_path', '../escape.json'), ('schema_version', '99')]:
            forged = deepcopy(obj); forged[key] = value; errors = validate(forged, 'artifact', root=OWNER)+verify_payloads(forged, root=OWNER)
            assert errors; controls.append({'role': role, 'mutation': key, 'rejected': True, 'errors': errors})
    for raw, site in zip(acq['rows'], report['sites'], strict=True):
        key = raw['site_id']; name = 'poa-bridge-'+key+'.dataset.json'; artifact = artifacts['raw-'+key]; rows = record.load(STAGE/raw['body']['path'])['outputs']['hourly']
        groups = [{'name': 'exposed-'+str(y), 'record_ids': [key+':'+r['time'] for r in rows if r['time'].startswith(str(y))]} for y in (2021, 2022, 2023)]
        obj = {'schema_version': '0.1.0', 'dataset_id': 'EN-01:POA:1.0.0:'+key, 'project_id': 'EN-01',
               'payload': {'artifact_id': artifact['artifact_id'], 'sha256': artifact['payload_sha256'], 'hash_scope': 'payload', 'locator': artifact['payload_path']},
               'source_url': raw['url'], 'source_version': 'PVGIS5.3-seriescalc;ERA5;tilt30/aspect0;raw SHA256 '+raw['body']['sha256'], 'accessed_on': raw['recorded_at'][:10],
               'evidence_class': 'derived', 'rights': {'status': 'permission_confirmed',
                   'basis': 'PVGIS publisher usage conditions: https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/general-information/usage-conditions-data-protection_en . Attribution:Photovoltaic Geographic Information System (PVGIS) of the European Commission Joint Research Centre.',
                   'allowed_uses': ['local research', 'derived conditional model summaries', 'redistribution with publisher acknowledgment'], 'redistribution': 'allowed'},
               'sensitivity': 'public_nonpersonal', 'row_count': len(rows), 'splits': groups,
               'split_policy': {'grouping_key': 'site_id plus UTCcalendar year;source centre timestamp retained',
                                'time_policy': 'ERA5hourly means HH:30mapped to explicit one-hour UTCwindows;not subhourly recovery,TMY or imputation',
                                'deduplication_policy': 'Unique site/timeIDs,complete calendar and exact horizontal-parent weather join;geographic/year groups not presumed independent',
                                'holdout_access_policy': 'Every acquired site-year exposed;no protected empirical holdout'},
               'parent_dataset_ids': ['EN-01:PVGIS:1.0.2:'+key], 'limitations': limitations}
        assert not validate(obj, 'dataset', root=OWNER), validate(obj, 'dataset', root=OWNER)
        assert not verify_payloads(obj, root=OWNER)
        assert sum(len(g['record_ids']) for g in groups) == site['total']['hours'] == 26280
        save(name, obj, check); envelopes.append({'role': key, 'kind': 'dataset', 'path': name, 'sha256': record.sha(OUT/name)})
        for mutation in ('payload_hash', 'rights_enum', 'schema_version'):
            forged = deepcopy(obj)
            if mutation == 'payload_hash': forged['payload']['sha256'] = '0'*64
            elif mutation == 'rights_enum': forged['rights']['status'] = 'verified'
            else: forged['schema_version'] = '99'
            errors = validate(forged, 'dataset', root=OWNER)+verify_payloads(forged, root=OWNER)
            assert errors; controls.append({'role': key, 'mutation': mutation, 'rejected': True, 'errors': errors})
    save('poa-bridge-fnd.json', {'status': 'PASS', 'envelopes': envelopes, 'checks': controls, 'tamper_rejections': len(controls),
         'dataset_hour_identifiers': 78840, 'FND_source_changed': False, 'actual_subhourly_electricity_enclosed': False, 'empirical_PV_validation': False}, check)
    print({'status': 'PASS', 'envelopes': len(envelopes), 'tamper_rejections': len(controls)})


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('mode', choices=('negative', 'contracts')); p.add_argument('--check', action='store_true'); a = p.parse_args()
    if a.mode == 'negative': negative(a.check)
    else: contracts(a.check)
