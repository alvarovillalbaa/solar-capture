"""Refuse promoted or corrupted measured-source summaries and validate FND."""
import argparse
import copy
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/measured-module-intake-v1'
OUT = OWNER/'docs/results/2026/11-21'
spec = importlib.util.spec_from_file_location('_measured_module_auditor', STAGE/'audit.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
FREEZE = '8ab813aae77b19d4331ccbd90958b9b23a8b365192a301127f607c1db407e91a'


def negative():
    original = audit.load(STAGE/'results/study.json')
    audit.verify(original)
    changes = [
        ('erase-missingness', lambda d: d['intake'].update(missing_values=0)),
        ('drop-scheduled-source-row', lambda d: d['intake'].update(rows=3371)),
        ('change-point-table-digest', lambda d: d['CSV_sha256'].update({'rows.csv': '0'*64})),
        ('drop-source-body', lambda d: d['source_sha256'].pop(next(iter(d['source_sha256'])))),
        ('swap-source-coefficients', lambda d: d['summaries'][1].update(U0='25')),
        ('erase-refusals', lambda d: d['summaries'][0].update(refused_rows=0)),
        ('claim-zero-RMSE', lambda d: d['summaries'][0].update(RMSE_box=['0', '0'])),
        ('erase-negative-aggregation', lambda d: d['counts'].update(negative_aggregation_deltas=0)),
        ('claim-all-groups-complete', lambda d: d['counts'].update(complete_nominal_groups=d['counts']['hour_groups'])),
        ('rewrite-workbook-cell', lambda d: d['workbook']['selected_thermal_cells'][-1].update(value='6.84')),
        ('invent-UTC', lambda d: d.update(UTC_mapping_established=True)),
        ('invent-interval-means', lambda d: d.update(interval_mean_semantics_established=True)),
        ('promote-physical-validation', lambda d: d.update(physical_validation=True)),
        ('promote-native-admission', lambda d: d.update(native_admission=True))]
    checks = []
    for label, mutate in changes:
        fake = copy.deepcopy(original)
        mutate(fake)
        assert fake != original
        try:
            audit.verify(fake)
        except (AssertionError, ValueError, KeyError) as exc:
            checks.append({'case': label, 'rejected': True, 'error_class': type(exc).__name__})
        else:
            raise AssertionError('corruption accepted:'+label)
    report = {'status': 'PASS', 'complete_report_refusals': len(checks), 'checks': checks,
        'source_bodies_and_frozen_outcomes_changed': False, 'physical_validation': False}
    with (OUT/'pv-measured-source-negative.json').open('xb') as f:
        f.write(audit.enc(report))
    print(json.dumps({'status': 'PASS', 'refusals': len(checks)}))


def contracts():
    sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
    from research_contracts import validate, verify_payloads
    assert audit.sha(STAGE/'freeze.json') == FREEZE
    p = audit.load(STAGE/'protocol.json')
    units = p['units']
    created = datetime.now(timezone.utc).isoformat()
    artifacts, checks = [], []
    for label, relative, evidence in [
        ('raw-july', 'raw/2018_07.csv', 'literature'), ('characterization', 'raw/IEC61853_1-2.xlsx', 'literature'),
        ('freeze', 'freeze.json', 'derived'), ('study', 'results/study.json', 'derived'),
        ('audit', 'results/audit.json', 'derived'), ('source-review', 'reference.md', 'derived')]:
        path = STAGE/relative
        obj = {'schema_version': '0.1.0', 'artifact_id': 'EN-01:measured-module:1.0.0:'+label, 'project_id': 'EN-01',
            'artifact_type': 'ReportedModuleSampleEvidence', 'producer_version': 'sha256:'+FREEZE,
            'payload_schema': 'en01/measured-module/'+label+'/1.0.0', 'payload_path': str(path.relative_to(OWNER)),
            'payload_sha256': audit.sha(path), 'units': units, 'evidence_class': evidence,
            'provenance': {'created_at': created, 'producer_revision': 'sha256:'+FREEZE,
                'source_refs': ['successors/measured-module-intake-v1/reference.md',
                    'https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/'], 'parent_artifact_ids': []},
            'limitations': p['limits']}
        def errors(v):
            result = validate(v, 'artifact', root=OWNER)+verify_payloads(v, root=OWNER)
            if v['units'] != units:
                result.append({'code': 'conditional_source_units_mismatch', 'path': 'units'})
            return result
        assert not errors(obj), errors(obj)
        target = OUT/('pv-measured-source-'+label+'.artifact.json')
        with target.open('xb') as f:
            f.write(audit.enc(obj))
        artifacts.append({'path': target.name, 'sha256': audit.sha(target)})
        for kind in ['hash', 'producer', 'units']:
            fake = copy.deepcopy(obj)
            if kind == 'hash':
                fake['payload_sha256'] = '0'*64
            elif kind == 'producer':
                fake['producer_version'] = 'main'
            else:
                fake['units'] = dict(units, time='verified UTC interval means')
            result = errors(fake)
            assert result
            checks.append({'artifact': label, 'tamper': kind, 'rejected': True, 'structured_errors': result})
    rows = audit.load(STAGE/'results/study.json')['intake']['rows']
    dataset = {'schema_version': '0.1.0', 'dataset_id': 'EN-01:SUPSI-module:July2018:1.0.0', 'project_id': 'EN-01',
        'source_url': 'https://pvpmc.sandia.gov/app/uploads/sites/243/2022/10/2018_07.csv',
        'source_version': 'sha256:'+audit.sha(STAGE/'raw/2018_07.csv'), 'accessed_on': '2026-11-21',
        'evidence_class': 'literature', 'rights': {'status': 'unresolved', 'basis': 'Public source index calls this open; independent redistribution-rights determination pending',
            'allowed_uses': [], 'redistribution': 'requires_review'}, 'sensitivity': 'public_nonpersonal',
        'row_count': rows, 'parent_dataset_ids': [],
        'payload': {'artifact_id': 'EN-01:measured-module:1.0.0:raw-july', 'locator': 'successors/measured-module-intake-v1/raw/2018_07.csv',
            'sha256': audit.sha(STAGE/'raw/2018_07.csv'), 'hash_scope': 'payload'},
        'split_policy': {'grouping_key': 'one exposed physical module-month', 'time_policy': 'Literal source clock;timezone/window semantics unresolved',
            'holdout_access_policy': 'All July source data exposed; no independent untouched holdout',
            'deduplication_policy': 'Retain every source row and report literal duplicate counts; no silent deduplication'},
        'splits': [{'name': 'exposed-july-2018', 'record_ids': ['source-row:'+str(i) for i in range(rows)]}], 'limitations': p['limits']}
    found = validate(dataset, 'dataset', root=OWNER)+verify_payloads(dataset, root=OWNER)
    assert not found, found
    target = OUT/'pv-measured-source-dataset.json'
    with target.open('xb') as f:
        f.write(audit.enc(dataset))
    result = {'status': 'PASS', 'artifacts': artifacts, 'tamper_refusals': len(checks), 'checks': checks,
        'dataset_path': target.name, 'dataset_sha256': audit.sha(target), 'dataset_rows': rows,
        'rights_grant_claimed': False, 'empirical_admission': False, 'FND_source_changed': False}
    with (OUT/'pv-measured-source-fnd.json').open('xb') as f:
        f.write(audit.enc(result))
    print(json.dumps({'status': 'PASS', 'artifacts': len(artifacts), 'dataset_rows': rows, 'tamper_refusals': len(checks)}))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['negative', 'contracts'])
    globals()[p.parse_args().mode]()
