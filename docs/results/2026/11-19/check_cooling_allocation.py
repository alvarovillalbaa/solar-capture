"""Postcapture full-report refusals and separately owned FND-01 envelopes."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from fractions import Fraction as Q
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
OWNER = OUT.parents[3]
STAGE = OWNER/'successors/cooling-allocation-v1'
sys.path.insert(0, str(STAGE))
import common
import audit
from analyze_cooling_allocation import FREEZE, STUDY, AUDIT


def save_or_check(name, value, check):
    path = OUT/name
    if check:
        assert path.read_bytes() == common.encoded(value), name
    else:
        common.write(path, value)


def negative(check):
    p = common.checked(FREEZE); inputs = common.load(STAGE/'inputs.json')
    assert common.sha(STAGE/'results/study.json') == STUDY and common.sha(STAGE/'results/audit.json') == AUDIT
    report = common.load(STAGE/'results/study.json'); checks = []
    def variant(name, fn):
        bad = deepcopy(report); fn(bad)
        try:
            audit.verify(bad, p, inputs, FREEZE, STUDY)
        except ValueError as exc:
            checks.append({'mutation': name, 'rejected': True, 'reason': str(exc)})
        else:
            raise AssertionError('forged complete report accepted: '+name)
    variant('case_removed', lambda r: r['rows'].pop())
    variant('allocation_removed', lambda r: r['rows'][0]['equilibria'].pop())
    variant('case_forcing_changed', lambda r: r['rows'][0]['case'].__setitem__('G_W_m2', 999))
    variant('domain_margin_forged', lambda r: r['rows'][0]['domain'].__setitem__('front_slope_minus_feedback_W_m2K', Q(0)))
    variant('box_shifted', lambda r: r['rows'][0]['equilibria'][0]['box'].__setitem__('front_K', [v+Q(1, 100) for v in r['rows'][0]['equilibria'][0]['box']['front_K']]))
    variant('box_widened', lambda r: r['rows'][0]['equilibria'][0]['box']['front_K'].__setitem__(0, r['rows'][0]['equilibria'][0]['box']['front_K'][0]-Q(1, 100)))
    variant('DC_interval_changed', lambda r: r['rows'][0]['equilibria'][0]['DC_W_m2'].__setitem__(0, Q(1)))
    variant('endpoint_ranking_forged', lambda r: r['rows'][0]['optimum'].__setitem__('temperature_minimizing_endpoint', 'front'))
    variant('continuous_minimum_forged', lambda r: r['rows'][0]['optimum']['continuous_min_front_K'].__setitem__(0, Q(0)))
    variant('night_DC_gain_invented', lambda r: r['rows'][0]['optimum']['max_minus_balanced_DC_W_m2'].__setitem__(0, Q(1)))
    variant('physical_validation_promoted', lambda r: r.__setitem__('physical_validation', True))
    variant('counts_changed', lambda r: r['counts'].__setitem__('enclosed_equilibria', 1))
    assert 'kernel' not in sys.modules and 'study' not in sys.modules
    result = {'status': 'PASS', 'complete_report_tamper_rejections': len(checks), 'checks': checks,
              'primary_physics_modules_imported': False, 'source_sha256': common.sha(Path(__file__)),
              'scope': 'Twelve specific complete-report mutations;not an exhaustive or formal proof of checker correctness.'}
    save_or_check('cooling-allocation-negative-reports-v1.0.1.json', result, check)
    print({'status': 'PASS', 'complete_report_tamper_rejections': len(checks)})


def contracts(check):
    common.checked(FREEZE)
    sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
    from research_contracts import validate, verify_payloads
    envelopes = []; controls = []
    for role, path in [('freeze', STAGE/'freeze.json'), ('source-binding', STAGE/'source-binding.json'),
                       ('study', STAGE/'results/study.json'), ('audit', STAGE/'results/audit.json'),
                       ('analysis', OUT/'cooling-allocation-analysis.json')]:
        name = 'cooling-allocation-'+role+'.artifact.json'
        existing = common.load(OUT/name) if check else None
        created = existing['provenance']['created_at'] if check else datetime.now(timezone.utc).isoformat()
        obj = {'schema_version': '0.1.0', 'artifact_id': 'EN-01:cooling-allocation:1.0.0:'+role,
               'artifact_type': 'SteadyPVAllocation'+role.title(), 'project_id': 'EN-01',
               'producer_version': 'sha256:'+FREEZE, 'evidence_class': 'derived',
               'payload_path': str(path.relative_to(OWNER)), 'payload_sha256': common.sha(path),
               'payload_schema': 'en01/cooling-allocation-'+role+'/1.0.0',
               'units': {'temperature': 'K', 'power_per_aperture': 'W/m2', 'conductance_per_aperture': 'W/m2/K'},
               'provenance': {'created_at': created, 'producer_revision': 'sha256:'+FREEZE,
                              'source_refs': ['urn:sha256:'+FREEZE, 'urn:sha256:'+STUDY, 'urn:sha256:'+AUDIT],
                              'parent_artifact_ids': [] if role == 'freeze' else ['EN-01:cooling-allocation:1.0.0:freeze']},
               'limitations': ['Authored equilibrium equations and finite coefficients;exact rational boxes are arithmetic bounds,not physical confidence intervals.',
                               'Continuous endpoint argument is conditional on the written proxy-node model and checked hypotheses;no formal proof assistant or hardware feasibility.',
                               'Night DC is zero for every split. Potential DC gain does not establish net AC,annual yield or equal real cooling energy.',
                               'No measurements,calibrated material/sensor mapping,new empirical holdout,source export,fresh-install proof,publication or operating authority.',
                               'FND validates structural/raw integrity,not physical truth or the mathematical theorem.']}
        assert not validate(obj, 'artifact', root=OWNER), validate(obj, 'artifact', root=OWNER)
        assert not verify_payloads(obj, root=OWNER)
        save_or_check(name, obj, check)
        envelopes.append({'role': role, 'path': name, 'sha256': common.sha(OUT/name)})
        for key, value in [('payload_sha256', '0'*64), ('payload_path', '../escape.json'), ('schema_version', '99')]:
            bad = deepcopy(obj); bad[key] = value
            errors = validate(bad, 'artifact', root=OWNER)
            assert errors
            controls.append({'role': role, 'mutation': key, 'rejected': True, 'errors': errors})
    result = {'status': 'PASS', 'envelopes': envelopes, 'tamper_rejections': len(controls), 'checks': controls,
              'physical_validation': False, 'operating_authority': 'none', 'FND_source_changed': False,
              'producer_immutable_freeze_SHA': FREEZE}
    save_or_check('cooling-allocation-fnd.json', result, check)
    print({'status': 'PASS', 'envelopes': len(envelopes), 'tamper_rejections': len(controls)})


def native(check):
    sys.path.insert(0, str(OWNER))
    sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
    from scripts.study import check_freeze
    from research_contracts import validate, validate_bundle
    check_freeze()
    for row in common.load(OWNER/'docs/sources/package-provenance.json')['files']:
        assert common.sha(OWNER/row['path']) == row['sha256']
    docs = {}
    for path in sorted((OWNER/'results/contracts').glob('*.json')):
        if path.name == 'weather-index.json':
            continue
        kind = 'artifact' if path.stem.endswith('-artifact') else 'result' if path.stem.endswith('-result') else path.stem
        obj = common.load(path)
        assert not validate(obj, kind, root=OWNER), path
        docs[path.name] = obj
    bundles = 0
    for name, result in docs.items():
        if name.endswith('-result.json'):
            experiment = docs['experiment.json']
            bundle = {'artifact': docs['weather-artifact.json'], 'dataset': docs['dataset.json'], 'experiment': experiment, 'result': result,
                      'bindings': {'protocol': {'locator': 'protocols/study.json', 'sha256': experiment['protocol_sha256']},
                                   'dependency_lock': {'locator': 'environment.json', 'sha256': experiment['dependency_lock_sha256']}}}
            assert not validate_bundle(bundle, root=OWNER)
            bundles += 1
    value = {'status': 'PASS', 'native_envelopes': len(docs), 'native_linked_result_bundles': bundles,
             'native_freeze_and_source_package_hashes_checked': True,
             'old_annual_trajectories_recomputed_this_turn': False, 'source_export_or_fresh_installation': False,
             'scope': 'Read-only original freeze,source package and existing payload/bundle integrity;native unit execution recorded separately.'}
    save_or_check('cooling-allocation-native-integrity.json', value, check)
    print(value)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('negative', 'contracts', 'native'))
    parser.add_argument('--check', action='store_true'); args = parser.parse_args()
    if args.mode == 'negative':
        negative(args.check)
    elif args.mode == 'contracts':
        contracts(args.check)
    else:
        native(args.check)
