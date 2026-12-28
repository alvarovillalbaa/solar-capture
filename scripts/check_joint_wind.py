"""Complete source-matrix report/table refusals and bounded FND transport."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import sys
from analyze_joint_wind import accepted, graph, audit, record, OWNER, STAGE, OUT, FREEZE, STUDY, AUDIT


def negative(check):
    _, baseline, _ = accepted()
    audit.verify(baseline, FREEZE, STUDY)
    raw = record.read_table(baseline['hour_table'])
    lines = raw.splitlines(keepends=True)
    def false_budget(r):
        r['groups'][0]['budget_counts']['1']['ALL_PROFILES_WITHIN_BUDGET'] += 1
    mutations = [
        ('drop_group', lambda r: r['groups'].pop()),
        ('erase_source_hours', lambda r: r['counts'].update(source_hours=0)),
        ('false_units', lambda r: r['unit_roles'].update(model_module_temperature='K')),
        ('claim_physical_coverage', lambda r: r.update(physical_temperature_coverage=True)),
        ('change_reference_coefficient', lambda r: r['parameters'].update(U1='0')),
        ('erase_critical_case', lambda r: r['critical_cases'].pop()),
        ('false_affine_dual', lambda r: r['critical_cases'][0]['proof']['upper_dual'].__setitem__(0, '0')),
        ('false_budget_count', false_budget)]
    checks = []
    for name, mutate in mutations:
        fake = deepcopy(baseline)
        mutate(fake)
        try:
            audit.verify(fake, FREEZE, STUDY)
        except ValueError as exc:
            checks.append({'case': name, 'rejected': True, 'structured_errors': [{'code': 'joint_wind_report_refused', 'reason': str(exc)}]})
        else:
            raise ValueError('forged complete report accepted:' + name)
    table_mutations = [('drop_last_hour', b''.join(lines[:-1])), ('duplicate_first_hour', b''.join(lines[:2] + [lines[1]] + lines[3:])),
        ('false_temperature', raw.replace(b',2.420000,', b',999.000000,', 1)), ('false_header', raw.replace(b'upper_mean_up_C', b'upper_mean_up_K', 1))]
    for name, fake in table_mutations:
        if fake == raw:
            # The first-hour source air is only a location marker;use a schema-valid
            # changed numeric field even if that particular value was not present.
            cells = lines[1].decode().rstrip('\r\n').split(',')
            cells[-2] = '999.000000'
            fake = lines[0] + (','.join(cells) + '\r\n').encode() + b''.join(lines[2:])
        try:
            audit.verify(baseline, FREEZE, STUDY, table_override=fake)
        except ValueError as exc:
            checks.append({'case': name, 'rejected': True, 'structured_errors': [{'code': 'joint_wind_table_refused', 'reason': str(exc)}]})
        else:
            raise ValueError('forged whole table accepted:' + name)
    result = {'status': 'PASS', 'positive_baseline_recomputed': True, 'complete_report_refusals': 8, 'complete_table_refusals': 4,
        'checks': checks, 'checker_sha256': record.sha(Path(__file__)), 'exceptions_counted': ['ValueError'],
        'independent_reconstruction_memoization': 'Pure frozen-source reconstruction reused after first full independent matrix;source hashes rechecked on every verification.',
        'on_disk_scientific_inputs_or_outputs_changed': False}
    path = OUT / 'joint-wind-negative.json'
    if check:
        if path.read_bytes() != record.encoded(result):
            raise ValueError('negative readback differs')
    else:
        record.exclusive(path, result)
    print({'status': 'PASS', 'report_refusals': 8, 'table_refusals': 4, 'corruptions_reexecuted': True})


def contracts(check):
    sys.path.insert(0, str(OWNER.parent / 'research-contracts/src'))
    from research_contracts import validate, verify_payloads
    p, report, _ = accepted()
    path = OUT / 'joint-wind-fnd.json'
    created = record.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    payloads = {'freeze': STAGE / 'freeze.json', 'source-binding': STAGE / 'source-binding.json', 'source-review': STAGE / 'source-review.json',
        'study': STAGE / 'results/study.json', 'audit': STAGE / 'results/audit.json', 'analysis': OUT / 'joint-wind-analysis.json',
        'groups': OUT / 'joint-wind-groups.csv', 'hours': STAGE / 'results/hours.csv.gz'}
    def errors(obj):
        found = validate(obj, 'artifact', root=OWNER) + verify_payloads(obj, root=OWNER)
        if obj['units'] != p['unit_roles']:
            found.append({'code': 'joint_wind_units_differ'})
        if obj['payload_schema'] in ['en01/joint-wind-envelope/study/1.0.0', 'en01/joint-wind-envelope/hours/1.0.0']:
            found += graph(report, p)
        return found
    artifacts, checks = [], []
    for role, payload in payloads.items():
        obj = {'schema_version': '0.1.0', 'artifact_id': 'EN-01:joint-wind-envelope:1.0.0:' + role, 'project_id': 'EN-01',
            'artifact_type': 'SharpConditionalJointMeanTemperature', 'producer_version': 'sha256:' + FREEZE,
            'payload_schema': 'en01/joint-wind-envelope/' + role + '/1.0.0', 'payload_path': str(payload.relative_to(OWNER)), 'payload_sha256': record.sha(payload),
            'units': dict(p['unit_roles']), 'evidence_class': 'derived',
            'provenance': {'created_at': created, 'producer_revision': 'sha256:' + FREEZE,
                'source_refs': ['urn:sha256:' + record.sha(STAGE / 'source-binding.json'), 'https://pvpmc.sandia.gov/modeling-guide/2-dc-module-iv/module-temperature/faiman-module-temperature-model/'], 'parent_artifact_ids': []},
            'limitations': [
                'All78840reused hourly incident-POA/10mwind means remain. They are reanalysis-derived resources,not newly acquired module-temperature measurements or an untouched holdout.',
                'Sharp attained bounds apply to the separate steady Faiman reference with fixed25/6.84coefficients and authored supports G0..2000W/m2,W0..60m/s. Coefficients and wind height are not physically calibrated for these sites.',
                'Arbitrary joint irradiance/wind profiles preserve both source means. Up to3finite atoms attain the extrema. Profiles have no smoothness,dwell,rate or thermal-memory constraints and do not reconstruct weather.',
                'Every affine dual is checked over the whole joint rectangle via exact quadratic gaps;every finite primal matches means/objective. Source tokens,Fraction,theory,I/O and integer summary bookkeeping remain shared. No formal proof checker or independent physics.',
                'Hourly display is outward at6decimals;group means use certified1e-9Kinteger enclosures. These are computational bounds,not meter or physical uncertainty intervals. Whole-group coverage is withheld if any mean is outside support.',
                'The study transitively binds complete compressed/canonical hourly CSVand6old raw source bodies. Generic payload hashing alone does not establish that graph or mathematical validity;the adapter checks identities,units,scope and complete table shape.',
                'Public five-minute measured data were discovered but not acquired after download/cache/DNSfailures. Source rights,sensor/time mappings,metrology and independent empirical validation remain pending.',
                'No enclosure of old finite-capacity/radiative/coupled-electrical models,actual temperature,thermal identification,cooling gain,annual electricity,native/consumer admission,hardware,publication or operating authority. All old scientific outputs/failures remain unchanged;source export/fresh install remain storage-gated.']}
        found = errors(obj)
        if found:
            raise ValueError(found)
        artifact_path = OUT / ('joint-wind-' + role + '.artifact.json')
        if check:
            if artifact_path.read_bytes() != record.encoded(obj):
                raise ValueError('FND artifact differs')
        else:
            record.exclusive(artifact_path, obj)
        artifacts.append({'path': artifact_path.name, 'sha256': record.sha(artifact_path)})
        for kind in ['payload', 'producer', 'units']:
            fake = deepcopy(obj)
            if kind == 'payload':
                fake['payload_sha256'] = '0' * 64
            elif kind == 'producer':
                fake['producer_version'] = 'main'
            else:
                fake['units']['wind10m'] = 'km/h'
            found = errors(fake)
            if not found:
                raise ValueError('FND forgery accepted')
            checks.append({'artifact': role, 'tamper': kind, 'rejected': True, 'structured_errors': found})
    transitive = []
    for kind in ['drop_source', 'duplicate_source_path', 'canonical_table_hash']:
        fake = deepcopy(report)
        if kind == 'drop_source':
            fake['sources'].pop()
        elif kind == 'duplicate_source_path':
            fake['sources'][1]['POA_path'] = fake['sources'][0]['POA_path']
        else:
            fake['hour_table']['canonical_sha256'] = '0' * 64
        found = graph(fake, p)
        if not found:
            raise ValueError('transitive source/table forgery accepted')
        transitive.append({'tamper': kind, 'rejected': True, 'structured_errors': found})
    result = {'status': 'PASS', 'created_at': created, 'artifacts': artifacts, 'checks': checks, 'transitive_checks': transitive,
        'generic_tamper_refusals': 24, 'transitive_source_table_refusals': 3, 'new_observation_dataset_issued': False,
        'FND_source_changed': False, 'physical_validation': False}
    if check:
        if path.read_bytes() != record.encoded(result):
            raise ValueError('FND readback differs')
    else:
        record.exclusive(path, result)
    print({'status': 'PASS', 'artifacts': 8, 'generic_refusals': 24, 'transitive_refusals': 3})


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['negative', 'contracts'])
    cli.add_argument('--check', action='store_true')
    a = cli.parse_args()
    globals()[a.mode](a.check)
