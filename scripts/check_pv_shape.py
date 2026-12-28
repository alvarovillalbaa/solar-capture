"""Verify the steady PV shape study and its portable evidence envelopes."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
from hashlib import sha256
import sys

OWNER = Path(__file__).resolve().parents[1]
OUT = OWNER/'docs/results/2026/11-24'
STAGE = OWNER/'successors/pv-shape-v1.0.2'
sys.path.insert(0, str(STAGE))
import audit
import record

def admitted(freeze,study_sha,audit_sha):
    p = record.checked(freeze)
    study, verification = STAGE/'results/study.json', STAGE/'results/audit.json'
    assert record.sha(study) == study_sha and record.sha(verification) == audit_sha
    result = record.load(study)
    raw = (STAGE/'results/witnesses.csv').read_bytes()
    assert record.encoded(audit.check(result, raw, freeze, study_sha, p)) == verification.read_bytes()
    return result, raw, p


def verify_negative(result, raw, protocol, freeze, study_sha):
    checks = []
    mutations = {
        'missing_family': lambda r: r['families'].pop(),
        'wrong_pair_count': lambda r: r['families'][0].update(nonself_ordered_pair_checks=0),
        'false_upper': lambda r: r['families'][0].update(optimum_maximum_error_K='0'),
        'forged_certificate_row': lambda r: r['families'][0]['lower_certificate'].update(source_rows=[-1, 0]),
        'illegal_faiman_direction': lambda r: r['faiman_sandwich'].update(U1=-1),
        'unsupported_validation': lambda r: r.update(physical_validation=True),
    }
    for name, mutate in mutations.items():
        modified = deepcopy(result)
        mutate(modified)
        try:
            audit.check(modified, raw, freeze, study_sha, protocol)
        except ValueError as exc:
            assert str(exc)
            checks.append({'case': name, 'rejected': True, 'reason': str(exc)})
        else:
            raise AssertionError(name)
    lines = raw.decode().splitlines()
    fields = lines[1].split(',')
    assert fields[1] == 'PAIRED' and len(fields) == 10
    fields[-1] = '-1'
    lines[1] = ','.join(fields)
    corrupt = ('\n'.join(lines)+'\n').encode()
    try:
        audit.check({**result, 'assignment_sha256': sha256(corrupt).hexdigest()}, corrupt, freeze, study_sha, protocol)
    except ValueError as exc:
        assert str(exc) == 'all row temperature residuals'
        checks.append({'case': 'negative_prediction_with_matching_digest', 'rejected': True, 'reason': str(exc)})
    else:
        raise AssertionError('negative prediction')
    return checks


def contracts(result, protocol, created, freeze):
    from research_contracts import validate, verify_payloads

    parent_path = OWNER/'docs/results/2026/11-21/pv-classfit-study.artifact.json'
    source = record.load(parent_path)
    assert source['payload_sha256'] == record.PINS['successors/constant-faiman-v1/results/study.json']
    assert validate(source, 'artifact', root=OWNER)+verify_payloads(source, root=OWNER) == []
    sources = ['urn:sha256:'+v for v in record.PINS.values()]
    sources.append('urn:sha256:'+record.sha(STAGE/'source-binding.json'))
    producer = 'sha256:'+freeze
    parent_ids = [source['artifact_id']]

    def errors(obj):
        found = validate(obj, 'artifact', root=OWNER)+verify_payloads(obj, root=OWNER)
        for name, value in [('units', protocol['units']), ('producer_version', producer), ('evidence_class', 'derived')]:
            if obj[name] != value:
                found.append({'code': 'pv_shape_'+name, 'path': name})
        provenance = obj['provenance']
        if provenance['source_refs'] != sources or provenance['parent_artifact_ids'] != parent_ids or provenance['producer_revision'] != producer:
            found.append({'code': 'pv_shape_source_graph', 'path': 'provenance'})
        return found

    artifacts, checks = {}, []
    for name, location in [('freeze', 'freeze.json'), ('study', 'results/study.json'), ('audit', 'results/audit.json'), ('witnesses', 'results/witnesses.csv')]:
        payload = STAGE/location
        obj = {'schema_version': '0.1.0', 'artifact_id': f'EN-01:pv-shape:1.0.2:{name}',
            'project_id': 'EN-01', 'artifact_type': 'ExactSteadyTemperatureShapeEvidence', 'producer_version': producer,
            'payload_schema': f'en01/pv-shape/{name}/1.0.2', 'payload_path': str(payload.relative_to(OWNER)),
            'payload_sha256': record.sha(payload), 'units': protocol['units'], 'evidence_class': 'derived',
            'provenance': {'created_at': created, 'producer_revision': producer, 'source_refs': sources,
                'parent_artifact_ids': parent_ids}, 'limitations': protocol['limits']}
        assert not errors(obj), errors(obj)
        artifacts[f'pv-shape-{name}.artifact.json'] = obj
        mutations = {'payload_hash': ('payload_sha256', '0'*64), 'producer': ('producer_version', 'main'),
            'units': ('units', {**protocol['units'], 'temperature_difference': 'J'})}
        if name == 'study':
            mutations['false_empirical'] = ('evidence_class', 'empirical')
            mutations['wrong_parent'] = ('provenance', {**obj['provenance'], 'parent_artifact_ids': []})
            mutations['missing_source'] = ('provenance', {**obj['provenance'], 'source_refs': sources[:-1]})
        for label, (field, value) in mutations.items():
            found = errors({**obj, field: value})
            assert found, (name, label)
            checks.append({'artifact': name, 'case': label, 'rejected': True, 'structured_errors': found})
    return artifacts, {'status': 'PASS', 'created_at': created, 'source_ref_count': len(sources),
        'source_parent_artifact_sha256': record.sha(parent_path), 'cohort': result['cohort'],
        'checks': checks, 'physical_validation': False, 'new_measurements': 0}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true')
    for phase in ('freeze','study','audit'):
        cli.add_argument('--'+phase+'-sha256', required=True)
    args = cli.parse_args()
    result, raw, protocol = admitted(args.freeze_sha256,args.study_sha256,args.audit_sha256)
    name = 'pv-shape-portable.json'
    created = record.load(OUT/name)['created_at'] if args.check else datetime.now(timezone.utc).isoformat()
    payloads, receipt = contracts(result, protocol, created, args.freeze_sha256)
    receipt['negative_report_checks'] = verify_negative(result, raw, protocol, args.freeze_sha256, args.study_sha256)
    receipt['artifact_sha256'] = {name: sha256(record.encoded(body)).hexdigest() for name, body in payloads.items()}
    payloads[name] = receipt
    if not args.check:
        assert all(not (OUT/n).exists() for n in payloads)
    for name, body in payloads.items():
        if args.check:
            assert (OUT/name).read_bytes() == record.encoded(body), name
        else:
            record.write(OUT/name, body)
    print(json.dumps({'status': 'PASS', 'artifact_envelopes': len(receipt['artifact_sha256']),
        'envelope_refusals': len(receipt['checks']), 'report_refusals': len(receipt['negative_report_checks'])}))


if __name__ == '__main__':
    main()
