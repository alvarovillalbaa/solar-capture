"""Complete-report refusals against independent histories and FND-01 bindings."""
import argparse
import copy
from datetime import datetime, timezone
from decimal import localcontext
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/thermal-chronology-v1'
OUT = OWNER/'docs/results/2026/11-20'
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
import chron_records as record
import chron_audit as domain
FREEZE = '02bec9858bd91b1325825ac921d4fb8c87e67643cd378120d775c9898f060701'


def negative(check=False):
    p = record.checked(FREEZE)
    original = record.load(STAGE/'results/study.json')
    audit = record.load(STAGE/'results/audit.json')
    assert audit['status'] == 'PASS' and audit['study_sha256'] == record.sha(STAGE/'results/study.json') and audit['freeze_sha256'] == FREEZE
    with localcontext() as context:
        context.prec = 45
        assert domain.verify(original, audit['reconstructed'], p, FREEZE) == audit['comparison']
    mutations = [
        ('missing-history', lambda d: d['histories'].pop()),
        ('missing-month', lambda d: d['histories'][0]['months'].pop()),
        ('missing-year', lambda d: d['histories'][0]['years'].pop()),
        ('source-hash', lambda d: d['sources'][0].update(POA_sha256='0'*64)),
        ('forcing-order-substitution', lambda d: d['histories'][0].update(forcing_sha256='0'*64)),
        ('year-boundary-reset', lambda d: d['histories'][0]['years'][1]['initial_temperature_C'].__setitem__(1, 25)),
        ('annual-energy-invention', lambda d: d['histories'][0]['years'][0]['net_AC_J'].__setitem__(1, 0)),
        ('fan-import-erased', lambda d: d['histories'][1]['total'].update(auxiliary_J=0)),
        ('thermal-storage-erased', lambda d: d['histories'][0]['total']['storage_J'].__setitem__(1, 0)),
        ('wrong-energy-unit', lambda d: d['units'].update(energy='Wh')),
        ('physical-promotion', lambda d: d.update(physical_validation=True)),
        ('capacity-card-substitution', lambda d: d['histories'][0].update(heat_capacity_J_m2K=4001))]
    checks = []
    for name, mutate in mutations:
        fake = copy.deepcopy(original)
        mutate(fake)
        assert fake != original, name
        try:
            with localcontext() as context:
                context.prec = 45
                domain.verify(fake, audit['reconstructed'], p, FREEZE)
        except (AssertionError, ValueError, KeyError, TypeError) as error:
            checks.append({'case': name, 'rejected': True, 'structured_errors': [{'code': 'thermal_chronology_domain_rejection', 'type': type(error).__name__}]})
        else:
            raise AssertionError('corruption admitted:'+name)
    result = {'status': 'PASS', 'positive_baseline_verified': True, 'complete_report_corruptions_refused': len(checks),
        'checks': checks, 'study_sha256': record.sha(STAGE/'results/study.json'), 'audit_sha256': record.sha(STAGE/'results/audit.json'),
        'checker_sha256': record.sha(Path(__file__)), 'arithmetic_not_reexecuted_for_each_mutation': True}
    target = OUT/'thermal-chronology-negative.json'
    if check:
        assert target.read_bytes() == record.encoded(result)
    else:
        record.write(target, result)
    print({'status': 'PASS', 'complete_report_corruptions_refused': len(checks)})


def contracts(check=False):
    from research_contracts import validate, verify_payloads
    record.checked(FREEZE)
    target = OUT/'thermal-chronology-fnd.json'
    created = record.load(target)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    specs = [('freeze', STAGE/'freeze.json'), ('study', STAGE/'results/study.json'),
        ('audit', STAGE/'results/audit.json'), ('analysis', OUT/'thermal-chronology-analysis.json')]
    units = {'energy': 'J', 'temperature': 'degree Celsius', 'heat_capacity': 'J/m2/K', 'effective_irradiance': 'W/m2'}
    artifacts, checks = [], []
    def errors(obj):
        found = validate(obj, 'artifact', root=OWNER)+verify_payloads(obj, root=OWNER)
        if obj['units'] != units:
            found += [{'code': 'thermal_chronology_units', 'path': 'units'}]
        return found
    for name, payload in specs:
        obj = {'schema_version': '0.1.0', 'artifact_id': 'EN-01:thermal-chronology:1.0.0:'+name,
            'project_id': 'EN-01', 'artifact_type': 'ThermalChronologyEvidence', 'producer_version': 'sha256:'+FREEZE,
            'payload_schema': 'en01/thermal-chronology/'+name+'/1.0.0', 'payload_path': str(payload.relative_to(OWNER)),
            'payload_sha256': record.sha(payload), 'units': units, 'evidence_class': 'derived',
            'provenance': {'created_at': created, 'producer_revision': 'sha256:'+FREEZE,
                'source_refs': ['urn:sha256:'+FREEZE, 'urn:sha256:'+record.sha(STAGE/'source-binding.json')], 'parent_artifact_ids': []},
            'limitations': record.load(STAGE/'protocol.json')['limits']+[
                'These are derived numerical evidence in J. Rounded human tables use kWh/Wh with explicitly named descriptive guards. No FND declaration authenticates physical parameters or uncertainty.']}
        assert not errors(obj), errors(obj)
        path = OUT/('thermal-chronology-'+name+'.artifact.json')
        if check:
            assert path.read_bytes() == record.encoded(obj)
        else:
            record.write(path, obj)
        artifacts.append({'path': path.name, 'sha256': record.sha(path)})
        for kind in ['hash', 'producer', 'units']:
            fake = copy.deepcopy(obj)
            if kind == 'hash':
                fake['payload_sha256'] = '0'*64
            elif kind == 'producer':
                fake['producer_version'] = 'main'
            else:
                fake['units']['energy'] = 'kWh'
            found = errors(fake)
            assert found
            checks.append({'artifact': name, 'tamper': kind, 'rejected': True, 'structured_errors': found})
    result = {'status': 'PASS', 'created_at': created, 'artifacts': artifacts, 'checks': checks,
        'structured_tamper_refusals': len(checks), 'new_dataset_claimed': False, 'FND_source_changed': False}
    if check:
        assert target.read_bytes() == record.encoded(result)
    else:
        record.write(target, result)
    print({'status': 'PASS', 'FND_artifacts': len(artifacts), 'structured_tamper_refusals': len(checks)})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['negative', 'contracts'])
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    globals()[args.mode](args.check)
