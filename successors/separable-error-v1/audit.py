"""Independent raw-token primal/cycle checks; no graph optimizer imported."""
import argparse
from collections import Counter
from fractions import Fraction as F
import hashlib
from itertools import combinations
import records


def cycle_value(rows, certificate, allowance):
    lookup = {r['source_row']: r for r in rows}
    eta = F(allowance)
    product = F(1)
    cycle = certificate['cycle']
    assert 2 <= len(cycle) <= len({str(r['G']) for r in rows}) + len({str(r['T']) for r in rows})
    assert len({edge['from'] for edge in cycle}) == len(cycle)
    for j, edge in enumerate(cycle):
        assert set(edge) == {'from', 'to', 'source_row', 'side'}
        assert edge['to'] == cycle[(j + 1) % len(cycle)]['from']
        row = lookup[edge['source_row']]
        g, t = 'G:' + str(F(row['G'])), 'T:' + str(F(row['T']))
        p = F(row['P'])
        if edge['side'] == 'upper':
            assert (edge['from'], edge['to']) == (t, g)
            product *= p + p * eta
        else:
            assert edge['side'] == 'lower' and (edge['from'], edge['to']) == (g, t)
            product /= p - p * eta
    return product


def certificate(rows, obj, eta):
    eta = F(eta)
    assert F(obj['relative_allowance']) == eta and 0 <= eta < 1
    if obj['status'] == 'SEPARABLE_WITHIN_BOX':
        assert set(obj) == {'status', 'relative_allowance', 'positive_potentials'}
        potential = {k: F(v) for k, v in obj['positive_potentials'].items()}
        expected = {'G:' + str(F(r['G'])) for r in rows} | {'T:' + str(F(r['T'])) for r in rows}
        assert set(potential) == expected and all(v > 0 for v in potential.values())
        for row in rows:
            fit = potential['G:' + str(F(row['G']))] / potential['T:' + str(F(row['T']))]
            p = F(row['P'])
            assert p - p * eta <= fit <= p + p * eta
        return len(rows), 0
    assert obj['status'] == 'NO_SEPARABLE_FIT_IN_BOX'
    assert set(obj) == {'status', 'relative_allowance', 'cycle', 'cycle_multiplier'}
    product = cycle_value(rows, obj, eta)
    assert product == F(obj['cycle_multiplier']) < 1
    return 0, len(obj['cycle'])


def counterexample(actual, inp):
    rows = [{'source_row': 3 * i + j, 'G': F(i + 1), 'T': F(j + 1), 'P': F(value)}
            for i, line in enumerate(inp['authored_counterexample_power']) for j, value in enumerate(line)]
    assert actual['rows'] == records.pack(rows)
    eta = F(actual['test_allowance'])
    assert eta == F(1, 2) and len(actual['rectangle_tests']) == 9
    lookup = {(r['G'], r['T']): r['P'] for r in rows}
    expected = []
    for a, b in combinations([F(1), F(2), F(3)], 2):
        for c, d in combinations([F(1), F(2), F(3)], 2):
            A, B, C, D = lookup[a, c], lookup[b, d], lookup[a, d], lookup[b, c]
            ratio = A * B / (C * D)
            assert F(1, 9) <= ratio <= 9
            expected.append({'G': [a, b], 'T': [c, d], 'cross_ratio': ratio, 'individually_feasible': True})
    assert actual['rectangle_tests'] == records.pack(expected)
    assert certificate(rows, actual['global_refusal'], eta)[1] == 6
    exact = F(actual['exact_global_minimum'])
    fit = F(actual['attaining_constant_fit'])
    assert exact == F(3, 5) and fit == F(4, 5)
    assert all(abs(fit - r['P']) <= exact * r['P'] for r in rows)
    assert cycle_value(rows, actual['global_refusal'], exact) == F(actual['critical_cycle_multiplier_at_minimum']) == 1
    # Each directed cycle alternates upper/lower; its multiplier strictly
    # increases with eta. Equality at3/5 excludes every eta<3/5.
    assert actual['authored_not_source_data'] and not actual['all_rectangles_suffice_for_joint_feasibility']
    assert set(actual) == {'rows', 'rectangle_tests', 'test_allowance', 'global_refusal', 'exact_global_minimum',
                           'attaining_constant_fit', 'critical_cycle_multiplier_at_minimum', 'authored_not_source_data',
                           'all_rectangles_suffice_for_joint_feasibility'}


def verify(study, pin):
    records.checked(pin)
    inp = records.load(records.HERE / 'inputs.json')
    sources = records.source(independent=True)
    parent = records.load(records.PARENT / 'results/study.json')
    old = {m['module']: m for m in parent['modules']}
    assert len(study['modules']) == len(sources) == 20
    primal_points = cycle_edges = 0
    for obj, source in zip(study['modules'], sources, strict=True):
        original = old[source['module']]['points']
        assert [(r['source_row'], r['G'], r['T'], r['P']) for r in source['rows']] == [
            (r['source_row'], F(r['irradiance_W_m2']), F(r['temperature_C']), F(r['p_mp_W'])) for r in original]
        anchor = next(r['P'] for r in source['rows'] if r['G'] == 1000 and r['T'] == 25)
        rows = [dict(r, P=r['P'] / anchor) for r in source['rows']]
        tech = source['source_technology']
        scope = 'UNAMBIGUOUS_CRYSTALLINE_LABEL_ONLY' if tech in inp['unambiguous_note_technologies'] else 'HIT_SCOPE_UNRESOLVED' if '(HIT)' in tech else 'NOTE_NOT_APPLIED'
        expected = {k: v for k, v in source.items() if k != 'rows'} | {
            'normalization_power_W': anchor, 'source_rows': [r['source_row'] for r in rows],
            'source_point_values_sha256': hashlib.sha256(records.encoded(source['rows'])).hexdigest(),
            'source_note_scope_view': scope, 'source_uncertainty_coverage_inferred': False}
        assert {k: v for k, v in obj.items() if k not in ['minimum', 'budget_certificates']} == records.pack(expected)
        minimum = obj['minimum']
        assert set(minimum) == {'relative_minimum_interval', 'lower_infeasibility', 'upper_feasibility', 'bisection_steps'}
        lo, hi = map(F, minimum['relative_minimum_interval'])
        assert 0 <= lo <= hi <= F(inp['initial_upper_allowance']) and hi - lo <= F(inp['maximum_bracket_width'])
        p, e = certificate(rows, minimum['upper_feasibility'], hi)
        primal_points += p
        cycle_edges += e
        assert p == 18
        if hi == 0:
            assert lo == 0 and minimum['lower_infeasibility'] is None and minimum['bisection_steps'] == 0
        else:
            p, e = certificate(rows, minimum['lower_infeasibility'], lo)
            primal_points += p
            cycle_edges += e
            assert e and minimum['bisection_steps'] == inp['bisection_steps']
        assert len(obj['budget_certificates']) == len(inp['relative_allowances'])
        for cert, eta in zip(obj['budget_certificates'], inp['relative_allowances'], strict=True):
            p, e = certificate(rows, cert, eta)
            primal_points += p
            cycle_edges += e
    all_budgets = [c for m in study['modules'] for c in m['budget_certificates']]
    counts = {'source_module_labels': len(sources), 'published_rows': sum(len(s['rows']) for s in sources),
              'global_minimum_brackets': len(sources), 'budget_certificates': len(all_budgets),
              'budget_statuses': dict(Counter(c['status'] for c in all_budgets)),
              'note_scope_views': dict(Counter(m['source_note_scope_view'] for m in study['modules']))}
    counterexample(study['authored_counterexample'], inp)
    expected = {'version': records.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'source_binding_sha256': records.sha(records.HERE / 'source-binding.json'),
                'parent_study_sha256': records.sha(records.PARENT / 'results/study.json'), 'parent_audit_sha256': records.sha(records.PARENT / 'results/audit.json'),
                'counts': counts, 'parent_numerical_proofs_accepted_not_rerun': True, 'new_measurements': 0, 'new_source_bodies': 0,
                'physical_uncertainty_coverage_verified': False, 'physical_separability_established': False,
                'native_DC_model_admitted_or_changed': False, 'annual_yield_validated': False, 'physical_validation': False, 'operating_authority': 'none'}
    assert {k: v for k, v in study.items() if k not in ['modules', 'authored_counterexample']} == records.pack(expected)
    return {'version': records.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'study_sha256': records.sha(records.HERE / 'results/study.json'),
            'counts': counts, 'independent_primal_point_inequalities': primal_points, 'independent_cycle_edge_checks': cycle_edges,
            'independent_global_optimum_brackets': 20, 'source_power_tokens_reparsed': 360,
            'graph_optimizer_or_new_primary_model_imported': False, 'shared_legacy_source_IO_and_written_reduction': True,
            'parent_numeric_proofs_accepted_not_rerun': True, 'formal_proof_assistant': False, 'physical_validation': False}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['capture', 'replay'])
    p.add_argument('--freeze-sha256', required=True)
    p.add_argument('--study-sha256', required=True)
    p.add_argument('--audit-sha256')
    args = p.parse_args()
    assert records.sha(records.HERE / 'results/study.json') == args.study_sha256
    obj = verify(records.load(records.HERE / 'results/study.json'), args.freeze_sha256)
    path = records.HERE / 'results/audit.json'
    if args.mode == 'capture':
        records.write(path, obj)
    elif records.sha(path) != args.audit_sha256 or path.read_bytes() != records.encoded(obj):
        raise ValueError('exact audit replay')
    print({'status': 'PASS', 'mode': args.mode, 'sha256': records.sha(path), 'counts': obj['counts']})
