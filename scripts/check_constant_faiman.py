"""Whole-report/CSV refusal controls and standard derived FND evidence."""
import argparse
import copy
import csv
from datetime import datetime, timezone
import io
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/constant-faiman-v1'
READER = STAGE/'audit-v1.0.1'
OUT = OWNER/'docs/results/2026/11-21'
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(READER))
sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
import record
import reader
from analyze_constant_faiman import PINS, csv_bytes


def negative(check=False):
    obj = record.load(STAGE/'results/study.json')
    raw = (STAGE/'results/rows.csv').read_bytes()
    pin = PINS['audit-v1.0.1/freeze.json']
    positive = reader.verify(obj, raw, pin)
    assert record.encoded(positive) == (READER/'results/audit.json').read_bytes()
    protocol = reader.canonical_protocol(record.load(STAGE/'protocol.json'))
    audit = reader.original_auditor()
    dual = next(i for i, q in enumerate(obj['compatibility']['bisections']) if q['status'] == 'GLOBAL_DUAL_REFUTATION')
    first_positive = next(i for i, q in enumerate(obj['compatibility']['bisections']) if q['status'] == 'FINITE_POSITIVE_WITNESS')
    mutations = [
        ('eligible-count', lambda d: d['counts'].update(eligible_rows=3145)),
        ('old-seed-coefficient', lambda d: d['compatibility']['seed_cards'][0].update(U1='0')),
        ('missing-bisection', lambda d: d['compatibility']['bisections'].pop()),
        ('dual-zero-weight', lambda d: d['compatibility']['bisections'][dual]['certificate']['terms'][0].update(weight='0')),
        ('dual-zero-rhs', lambda d: d['compatibility']['bisections'][dual]['certificate'].update(weighted_rhs='0')),
        ('positive-witness-coefficient', lambda d: d['compatibility']['bisections'][first_positive].update(U0='1')),
        ('derived-box-cap', lambda d: d['compatibility']['derived_box'].update(U0_upper='100')),
        ('zero-error-claim', lambda d: d['compatibility'].update(minimax_interval_K=['0', '0'])),
        ('attainment-promotion', lambda d: d['compatibility'].update(finite_optimizer_attainment_claimed=True)),
        ('physical-promotion', lambda d: d.update(physical_validation=True)),
        ('identification-promotion', lambda d: d.update(physical_parameter_identification=True)),
        ('holdout-promotion', lambda d: d.update(independent_holdout=True)),
        ('native-promotion', lambda d: d.update(native_admission=True)),
        ('energy-promotion', lambda d: d.update(energy_computed=True)),
        ('extra-outlier-removal', lambda d: d.update(outliers_removed=1)),
        ('budget-loss', lambda d: d['compatibility']['registered_budget_queries'].pop()),
    ]
    checks = []
    for name, change in mutations:
        fake = copy.deepcopy(obj)
        change(fake)
        try:
            audit.verify(fake, raw, protocol, reader.PRIMARY_FREEZE)
        except (AssertionError, ValueError, KeyError) as exc:
            checks.append({'case': name, 'rejected': True, 'structured_errors': [{'code': 'constant_faiman_scientific_mismatch', 'message': str(exc)}]})
        else:
            raise AssertionError('corruption accepted:'+name)
    table = list(csv.DictReader(io.StringIO(raw.decode())))
    edited = copy.deepcopy(table)
    paired = next(i for i, r in enumerate(edited) if r['status'] == 'PAIRED')
    edited[paired]['upper_witness_prediction'] = '0'
    for name, damaged in [('missing-source-row', csv_bytes(table[:-1])), ('altered-final-prediction', csv_bytes(edited))]:
        try:
            audit.verify(obj, damaged, protocol, reader.PRIMARY_FREEZE)
        except (AssertionError, ValueError, KeyError) as exc:
            checks.append({'case': name, 'rejected': True, 'structured_errors': [{'code': 'constant_faiman_CSV_mismatch', 'message': str(exc)}]})
        else:
            raise AssertionError('CSV corruption accepted:'+name)
    result = {'status': 'PASS', 'positive_complete_audit': True, 'complete_record_or_CSV_refusals': len(checks),
              'checks': checks, 'checker_sha256': record.sha(Path(__file__)), 'study_sha256': PINS['results/study.json'],
              'reader_freeze_sha256': pin, 'immutable_source_admission_cached_for_negative_checks': True}
    path = OUT/'pv-classfit-negative.json'
    if check:
        assert path.read_bytes() == record.encoded(result)
    else:
        record.write(path, result)
    print(record.encoded({'status': 'PASS', 'scientific_refusals': len(checks)}).decode(), end='')


def contracts(check=False):
    from research_contracts import validate, verify_payloads
    reader.checked(PINS['audit-v1.0.1/freeze.json'])
    target = OUT/'pv-classfit-fnd.json'
    created = record.load(target)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    units = {'temperature': 'degC', 'temperature_difference': 'K', 'irradiance': 'W/m2', 'wind': 'm/s',
             'U0': 'W/(m2 K)', 'U1': 'W s/(m3 K)'}
    parent = record.load(OUT/'pv-measured-source-study.artifact.json')['artifact_id']
    artifacts, checks = [], []

    def errors(item):
        found = validate(item, 'artifact', root=OWNER)+verify_payloads(item, root=OWNER)
        if item['units'] != units:
            found.append({'code': 'constant_faiman_units', 'path': 'units'})
        return found

    payloads = [('primary-freeze', 'successors/constant-faiman-v1/freeze.json'),
                ('study', 'successors/constant-faiman-v1/results/study.json'),
                ('source-rows', 'successors/constant-faiman-v1/results/rows.csv'),
                ('reader-freeze', 'successors/constant-faiman-v1/audit-v1.0.1/freeze.json'),
                ('audit', 'successors/constant-faiman-v1/audit-v1.0.1/results/audit.json'),
                ('analysis', 'docs/results/2026/11-21/pv-classfit-analysis.json'),
                ('supports', 'docs/results/2026/11-21/pv-classfit-supports.csv')]
    for name, payload in payloads:
        item = {'schema_version': '0.1.0', 'artifact_id': 'EN-01:constant-faiman:1.0.0:reader1.0.1:'+name,
                'project_id': 'EN-01', 'artifact_type': 'ExposedSampleModelClassEvidence',
                'producer_version': 'sha256:'+PINS['audit-v1.0.1/freeze.json'],
                'payload_schema': 'en01/constant-faiman/'+name+'/1.0.0-reader1.0.1',
                'payload_path': payload, 'payload_sha256': record.sha(OWNER/payload), 'units': units,
                'evidence_class': 'derived', 'provenance': {'created_at': created,
                    'producer_revision': 'sha256:'+PINS['audit-v1.0.1/freeze.json'],
                    'source_refs': ['successors/constant-faiman-v1/model.md', 'successors/constant-faiman-v1/source-review.md'],
                    'parent_artifact_ids': [parent]},
                'limitations': ['One exposed module-month and conditional source units. No new measurement,empirical holdout or independent replication.',
                    'Global uniform sample compatibility only. This is neither physical coefficient identification nor active-cell temperature validation.',
                    'No outlier deletion,clock fit,metrology tolerance,probability,energy integration,native or EN03admission.',
                    'First exact-spelling metadata refusal retained;versioned reader changes no coefficient value or primary scientific result.']}
        assert not errors(item), errors(item)
        path = OUT/('pv-classfit-'+name+'.artifact.json')
        if check:
            assert path.read_bytes() == record.encoded(item)
        else:
            record.write(path, item)
        artifacts.append({'path': path.name, 'sha256': record.sha(path)})
        for kind in ['hash', 'producer', 'units']:
            fake = copy.deepcopy(item)
            if kind == 'hash':
                fake['payload_sha256'] = '0'*64
            elif kind == 'producer':
                fake['producer_version'] = 'main'
            else:
                fake['units']['temperature_difference'] = 'degC'
            found = errors(fake)
            assert found
            checks.append({'artifact': name, 'tamper': kind, 'rejected': True, 'structured_errors': found})
    result = {'status': 'PASS', 'created_at': created, 'artifacts': artifacts, 'checks': checks,
              'structured_tamper_refusals': len(checks), 'new_source_dataset_claimed': False,
              'FND_source_changed': False, 'physical_validation': False}
    if check:
        assert target.read_bytes() == record.encoded(result)
    else:
        record.write(target, result)
    print(record.encoded({'status': 'PASS', 'artifacts': len(artifacts), 'tamper_refusals': len(checks)}).decode(), end='')


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['negative', 'contracts'])
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    globals()[args.mode](args.check)
