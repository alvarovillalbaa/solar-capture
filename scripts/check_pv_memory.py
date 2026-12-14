"""Verify coherent-trace comparisons and derived FND-01 evidence."""
import argparse
from datetime import datetime, timezone
from fractions import Fraction as Q
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
OUT = OWNER/'docs/results/2026/11-24'
STAGE = OWNER/'successors/pv-memory-v1'
PREFIX = 'pv-memory-'
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
import record
from research_contracts import validate, verify_payloads

UNITS = {'memory': '1', 'irradiance': 'W/m2', 'wind': 'm/s', 'temperature_difference': 'K', 'time': 's'}
PARENT = OUT/'pv-shape-study.artifact.json'


def analysis(study, study_sha, p):
    summary = {}
    for side in p['forcing_sides']:
        summary[side] = {}
        for family in p['families']:
            case = study['roles'][side][family]
            best = min(case['coherent_candidates'], key=lambda name: Q(case['coherent_candidates'][name]['maximum_error_K'][1]))
            candidate = case['coherent_candidates'][best]
            steady = Q(case['steady']['error_K'])
            lower, upper = map(Q, case['trace_optimum_bounds_K'])
            assert upper <= steady + Q(1, 2**p['trace_enclosure_bits'])
            assert upper == Q(candidate['maximum_error_K'][1])
            assert lower == Q(case['trace_relaxation']['error_K'])
            summary[side][family] = {
                'matched_steady_error_K': steady, 'conditional_optimum_K': case['conditional']['error_K'],
                'conditional_memory': case['conditional']['parameter'], 'trace_optimum_bounds_K': [lower, upper],
                'best_coherent_candidate': best, 'best_coherent_memory': candidate['memory'],
                'steady_minus_coherent_upper_K': steady-upper, 'trace_budgets': case['trace_budgets']}
    edges = set(study['edge_ids'])
    prior = {row: {'used_as_left_forcing': row+1 in edges, 'used_as_right_forcing': row in edges,
                   'incoming_link_refusal_reasons': study['row_ledger'][row]['link_reasons']} for row in (3343, 650)}
    return {'status': 'PASS', 'study_sha256': study_sha, 'counts': study['counts'], 'comparisons': summary,
            'prior_joint_order_certificate_row_usage': {str(k): v for k, v in prior.items()}, 'physical_validation': False}


def contracts(study, created):
    parent = record.load(PARENT)
    assert parent['payload_sha256'] == record.PINS['results/study.json']
    assert not validate(parent, 'artifact', root=OWNER) and not verify_payloads(parent, root=OWNER)
    sources = ['urn:sha256:'+h for h in record.PINS.values()]
    revision = 'sha256:'+study['freeze_sha256']

    def errors(doc):
        found = validate(doc, 'artifact', root=OWNER) + verify_payloads(doc, root=OWNER)
        for key, value in [('units', UNITS), ('producer_version', revision), ('evidence_class', 'derived')]:
            if doc[key] != value:
                found.append({'code': 'pv_memory_'+key, 'path': key})
        if doc['provenance']['source_refs'] != sources or doc['provenance']['parent_artifact_ids'] != [parent['artifact_id']]:
            found.append({'code': 'pv_memory_source', 'path': 'provenance'})
        return found

    payloads, rejections = {}, []
    for name, path in [('freeze', 'freeze.json'), ('study', 'results/study.json'), ('audit', 'results/audit.json')]:
        payload = STAGE/path
        obj = {'schema_version': '0.1.0', 'artifact_id': f'EN-01:pv-memory:1.0.0:{name}',
               'artifact_type': 'PVFirstOrderMemoryCertificate', 'project_id': 'EN-01',
               'producer_version': revision, 'payload_schema': f'en01/pv-memory/{name}/1.0.0',
               'payload_path': str(payload.relative_to(OWNER)), 'payload_sha256': record.sha(payload),
               'units': UNITS, 'evidence_class': 'derived', 'limitations': study['limits'],
               'provenance': {'created_at': created, 'producer_revision': revision, 'source_refs': sources,
                              'parent_artifact_ids': [parent['artifact_id']]}}
        assert not errors(obj)
        payloads[PREFIX+name+'.artifact.json'] = obj
        for case, mutation in [('hash', {'payload_sha256': '0'*64}), ('producer', {'producer_version': 'main'}),
                               ('units', {'units': {**UNITS, 'temperature_difference': 'W'}}),
                               ('source', {'provenance': {**obj['provenance'], 'source_refs': sources[:-1]}})]:
            found = errors({**obj, **mutation})
            assert found, (name, case)
            rejections.append({'role': name, 'case': case, 'rejected': True, 'structured_errors': found})
    return payloads, rejections


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true')
    a = cli.parse_args()
    paths = {n: STAGE/(n+'.json' if n == 'freeze' else 'results/'+n+'.json') for n in ('freeze', 'study', 'audit')}
    pins = {n: record.sha(path) for n, path in paths.items()}
    p = record.checked(pins['freeze'])
    s, proof = record.load(paths['study']), record.load(paths['audit'])
    assert s['status'] == proof['status'] == 'PASS' and s['counts'] == proof['counts']
    assert pins['freeze'] == s['freeze_sha256'] == proof['freeze_sha256'] and pins['study'] == proof['study_sha256']
    assert proof['literal_thermal_slots_checked'] == 4*s['counts']['literal_rows']
    name = PREFIX+'portable.json'
    created = record.load(OUT/name)['created_at'] if a.check else datetime.now(timezone.utc).isoformat()
    derived, refusals = contracts(s, created)
    data = analysis(s, pins['study'], p)
    derived[name] = {'status': 'PASS', 'created_at': created, 'pins': pins, 'checks': refusals,
                     'artifact_sha256': {n: record.digest(v) for n, v in derived.items()},
                     'analysis_sha256': record.digest(data), 'physical_validation': False}
    derived[PREFIX+'analysis.json'] = data
    if not a.check:
        assert all(not (OUT/n).exists() for n in derived)
    for n, document in derived.items():
        if a.check:
            assert (OUT/n).read_bytes() == record.encoded(document), n
        else:
            record.write(OUT/n, document)
    print('PASS: comparison summary, three FND-01 envelopes, twelve artifact refusals')


if __name__ == '__main__':
    main()
