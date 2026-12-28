"""Adversarial complete-report checks and unit-bound derived FND artifacts."""
import argparse
import copy
from datetime import datetime, timezone
from pathlib import Path
import sys
OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER / 'successors/separable-error-v1'
OUT = OWNER / 'docs/results/2026/11-19'
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(OWNER.parent / 'research-contracts/src'))
import records
import audit
FREEZE = '989f5173f7e5f110e32485e3770270833867238b12f9e96c077c9fa04c64b055'


def negative(check=False):
    original = records.load(STAGE / 'results/study.json')
    mutations = [
        ('missing-module', lambda d: d['modules'].pop()),
        ('missing-source-row', lambda d: d['modules'][0]['source_rows'].pop()),
        ('zero-minimum', lambda d: d['modules'][0]['minimum'].update(relative_minimum_interval=['0', '0'])),
        ('inflated-numerical-bracket', lambda d: d['modules'][0]['minimum'].update(relative_minimum_interval=['0', '1/2'])),
        ('forged-upper-potential', lambda d: d['modules'][0]['minimum']['upper_feasibility']['positive_potentials'].update({'G:100': '1000'})),
        ('zero-cycle-product', lambda d: d['modules'][0]['minimum']['lower_infeasibility'].update(cycle_multiplier='0')),
        ('open-cycle', lambda d: d['modules'][0]['minimum']['lower_infeasibility']['cycle'][0].update(to='T:999')),
        ('wrong-normalization', lambda d: d['modules'][0].update(normalization_power_W='1')),
        ('missing-budget', lambda d: d['modules'][0]['budget_certificates'].pop()),
        ('source-uncertainty-promotion', lambda d: d['modules'][0].update(source_uncertainty_coverage_inferred=True)),
        ('all-rectangles-suffice', lambda d: d['authored_counterexample'].update(all_rectangles_suffice_for_joint_feasibility=True)),
        ('native-admission-promotion', lambda d: d.update(native_DC_model_admitted_or_changed=True))]
    checks = []
    audit.verify(original, FREEZE)
    for label, mutate in mutations:
        fake = copy.deepcopy(original)
        mutate(fake)
        assert fake != original
        try:
            audit.verify(fake, FREEZE)
        except (AssertionError, ValueError, KeyError) as error:
            checks.append({'case': label, 'rejected': True, 'exception_type': type(error).__name__})
        else:
            raise AssertionError('forgery accepted:' + label)
    result = {'status': 'PASS', 'complete_report_corruptions_refused': len(checks), 'checks': checks,
              'checker_sha256': records.sha(Path(__file__)), 'study_sha256': records.sha(STAGE / 'results/study.json')}
    path = OUT / 'separable-error-negative.json'
    if check:
        assert path.read_bytes() == records.encoded(result)
    else:
        records.write(path, result)
    print({'status': 'PASS', 'complete_report_corruptions_refused': len(checks)})


def contracts(check=False):
    from research_contracts import validate, verify_payloads
    records.checked(FREEZE)
    path = OUT / 'separable-error-fnd.json'
    created = records.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    specs = [('freeze', STAGE / 'freeze.json'), ('source-binding', STAGE / 'source-binding.json'),
             ('study', STAGE / 'results/study.json'), ('audit', STAGE / 'results/audit.json'), ('analysis', OUT / 'separable-error-analysis.json')]
    units = {'power': 'W', 'irradiance': 'W/m^2', 'temperature': 'degC', 'relative_error': '1', 'normalized_power': '1', 'cycle_multiplier': '1'}
    artifacts, checks = [], []
    def errors(obj):
        found = validate(obj, 'artifact', root=OWNER) + verify_payloads(obj, root=OWNER)
        if obj['units'] != units:
            found += [{'code': 'separable_error_units', 'path': 'units'}]
        return found
    for name, payload in specs:
        obj = {'schema_version': '0.1.0', 'artifact_id': 'EN-01:separable-error:1.0.0:' + name, 'project_id': 'EN-01',
               'artifact_type': 'SeparableMatrixCorrectionEvidence', 'producer_version': 'sha256:' + FREEZE,
               'payload_schema': 'en01/separable-error/' + name + '/1.0.0', 'payload_path': str(payload.relative_to(OWNER)),
               'payload_sha256': records.sha(payload), 'units': units, 'evidence_class': 'derived',
               'provenance': {'created_at': created, 'producer_revision': 'sha256:' + FREEZE, 'source_refs': ['urn:sha256:' + FREEZE], 'parent_artifact_ids': []},
               'limitations': ['Global relative printed-point correction for arbitrary positive separable irradiance/temperature factors;not a native DC fit,physical accuracy or annual yield.',
                   'All20exposed matrices and360points constrain simultaneous fits. Minimum brackets are numerical certificates,not physical uncertainty intervals or independent validation.',
                   'Authored independent-point budgets0/0.5/1/2.8percent do not authenticate metrology coverage or physical correlations. Source crystalline-silicon footnote is not applied to other technologies;HITscope remains unresolved.',
                   'Source attribution,corrected quantities,sweep/history caveats and unresolved dataset rights remain in immutable parent. No new source body or observation dataset is claimed or redistributed.',
                   'New audit checks exact primal/cycle witnesses without the optimizer;source provenance and written reduction are shared. No formal proof,human physical review,material superiority,hardware or operating authority.']}
        assert not errors(obj), errors(obj)
        target = OUT / ('separable-error-' + name + '.artifact.json')
        if check:
            assert target.read_bytes() == records.encoded(obj)
        else:
            records.write(target, obj)
        artifacts.append({'path': target.name, 'sha256': records.sha(target)})
        for kind in ['hash', 'producer', 'units']:
            fake = copy.deepcopy(obj)
            if kind == 'hash':
                fake['payload_sha256'] = '0' * 64
            elif kind == 'producer':
                fake['producer_version'] = 'main'
            else:
                fake['units']['power'] = 'Wh'
            found = errors(fake)
            assert found
            checks.append({'artifact': name, 'tamper': kind, 'rejected': True, 'structured_errors': found})
    result = {'status': 'PASS', 'created_at': created, 'artifacts': artifacts, 'checks': checks, 'structured_tamper_refusals': len(checks),
              'new_observation_dataset_claimed': False, 'physical_validation': False, 'FND_source_changed': False}
    if check:
        assert path.read_bytes() == records.encoded(result)
    else:
        records.write(path, result)
    print({'status': 'PASS', 'FND_artifacts': len(artifacts), 'structured_tamper_refusals': len(checks)})


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['negative', 'contracts'])
    p.add_argument('--check', action='store_true')
    args = p.parse_args()
    globals()[args.mode](args.check)
