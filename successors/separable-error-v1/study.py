"""All-point retrospective global separability correction; no DC admission."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import hashlib
import time
import model
import records


def run(pin):
    protocol = records.checked(pin)
    inp = records.load(records.HERE / 'inputs.json')
    modules = []
    began = time.monotonic()
    for source in records.source():
        anchor = [r['P'] for r in source['rows'] if r['G'] == Q(inp['reference_irradiance_W_m2']) and r['T'] == Q(inp['reference_temperature_C'])]
        assert len(anchor) == 1
        rows = [dict(r, P=r['P'] / anchor[0]) for r in source['rows']]
        minimum = model.minimize(rows, inp['initial_upper_allowance'], inp['bisection_steps'])
        assert minimum['relative_minimum_interval'][1] - minimum['relative_minimum_interval'][0] <= Q(inp['maximum_bracket_width'])
        budgets = [model.feasible(rows, Q(eta)) for eta in inp['relative_allowances']]
        technology = source['source_technology']
        scope = 'UNAMBIGUOUS_CRYSTALLINE_LABEL_ONLY' if technology in inp['unambiguous_note_technologies'] else 'HIT_SCOPE_UNRESOLVED' if '(HIT)' in technology else 'NOTE_NOT_APPLIED'
        modules.append({k: v for k, v in source.items() if k != 'rows'} | {
            'normalization_power_W': anchor[0], 'source_rows': [r['source_row'] for r in rows],
            'source_point_values_sha256': hashlib.sha256(records.encoded(source['rows'])).hexdigest(),
            'minimum': minimum, 'budget_certificates': budgets, 'source_note_scope_view': scope,
            'source_uncertainty_coverage_inferred': False})
        if time.monotonic() - began > protocol['phase_wall_seconds']:
            raise ValueError('phase wall cap')
    all_budgets = [c for m in modules for c in m['budget_certificates']]
    counts = {'source_module_labels': len(modules), 'published_rows': sum(len(m['source_rows']) for m in modules),
              'global_minimum_brackets': len(modules), 'budget_certificates': len(all_budgets),
              'budget_statuses': dict(Counter(c['status'] for c in all_budgets)),
              'note_scope_views': dict(Counter(m['source_note_scope_view'] for m in modules))}
    assert counts['source_module_labels'] == inp['source_module_labels'] and counts['published_rows'] == inp['published_rows']
    return {'version': records.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'source_binding_sha256': records.sha(records.HERE / 'source-binding.json'),
            'parent_study_sha256': records.sha(records.PARENT / 'results/study.json'), 'parent_audit_sha256': records.sha(records.PARENT / 'results/audit.json'),
            'counts': counts, 'modules': modules, 'authored_counterexample': model.counterexample(inp),
            'parent_numerical_proofs_accepted_not_rerun': True, 'new_measurements': 0, 'new_source_bodies': 0,
            'physical_uncertainty_coverage_verified': False, 'physical_separability_established': False,
            'native_DC_model_admitted_or_changed': False, 'annual_yield_validated': False, 'physical_validation': False, 'operating_authority': 'none'}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['capture', 'replay'])
    p.add_argument('--freeze-sha256', required=True)
    p.add_argument('--study-sha256')
    args = p.parse_args()
    path = records.HERE / 'results/study.json'
    if args.mode == 'capture' and path.exists():
        raise ValueError('preserve first capture')
    if args.mode == 'replay' and records.sha(path) != args.study_sha256:
        raise ValueError('external study pin')
    obj = run(args.freeze_sha256)
    if args.mode == 'capture':
        records.write(path, obj)
    elif path.read_bytes() != records.encoded(obj):
        raise ValueError('exact study replay')
    print({'status': 'PASS', 'mode': args.mode, 'sha256': records.sha(path), 'counts': obj['counts']})
