"""Independent lexical/source reconstruction and solver-free certificate audit."""
import argparse
from collections import Counter
import csv
from datetime import datetime
from decimal import Decimal
from fractions import Fraction as Q
import hashlib
import io
import re
import record


def source_rows():
    header = ['Date', 'Time', 'Pm', 'Voc', 'Isc', 'Tbom', 'Gpoa', 'Gglob_hor', 'Gdiff_hor', 'RH_AIR', 'AIR_TEMP', 'WIND_SPEED']
    with (record.PARENT/'raw/2018_07.csv').open(newline='') as stream:
        reader = csv.DictReader(stream, delimiter=';')
        assert [n.strip() for n in reader.fieldnames] == header
        reader.fieldnames = [n.strip() for n in reader.fieldnames]
        records = list(reader)
    tape = hashlib.sha256()
    known = missing = 0
    rows = []
    for i, raw in enumerate(records):
        assert None not in raw and len(raw) == 12
        values = {}
        for name in header[2:]:
            token = raw[name].strip()
            if token in {'', 'NA', 'NaN', 'nan'}:
                number = None
                missing += 1
            else:
                assert re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?', token)
                number = Q(Decimal(token))
                known += 1
            tape.update(record.encoded([i, name, raw[name], str(number) if number is not None else None]))
            values[name] = number
        at = datetime.strptime(raw['Date']+' '+raw['Time'], '%d.%m.%Y %H:%M:%S')
        assert at.year == 2018 and at.month == 7
        reasons = []
        for name in ['Tbom', 'AIR_TEMP', 'Gpoa', 'WIND_SPEED']:
            if values[name] is None:
                reasons.append('missing:'+name)
        if values['Gpoa'] is not None and values['Gpoa'] < 0:
            reasons.append('negative:irradiance')
        if values['WIND_SPEED'] is not None and values['WIND_SPEED'] < 0:
            reasons.append('negative:wind')
        rows.append({'source_row': i, 'label': at.strftime('%Y-%m-%dT%H:%M:%S'), 'reasons': reasons,
                     'G': values['Gpoa'], 'wind': values['WIND_SPEED'], 'air': values['AIR_TEMP'], 'observed': values['Tbom'],
                     'rise': values['Tbom']-values['AIR_TEMP'] if values['Tbom'] is not None and values['AIR_TEMP'] is not None else None})
    intake = {'rows': len(rows), 'numeric_slots': known+missing, 'numeric_values': known, 'missing_values': missing,
              'all_cell_tape_sha256': tape.hexdigest(), 'first_label': rows[0]['label'], 'last_label': rows[-1]['label'],
              'duplicate_labels': len(rows)-len({r['label'] for r in rows})}
    return rows, intake


def equal(a, b):
    if record.encoded(a) != record.encoded(b):
        raise ValueError('record value or structure mismatch')


def check_primal(obj, rows, delta=None):
    expected_keys = {'status', 'U0', 'U1', 'maximum_absolute_residual_K', 'maximal_rows'}
    if delta is not None:
        expected_keys.add('allowance_K')
        equal(obj['allowance_K'], str(delta))
    equal(sorted(obj), sorted(expected_keys))
    equal(obj['status'], 'FINITE_POSITIVE_WITNESS')
    assert all(isinstance(obj[k], str) and str(Q(obj[k])) == obj[k] for k in ['U0', 'U1'])
    u0, u1 = Q(obj['U0']), Q(obj['U1'])
    assert u0 > 0 and u1 >= 0
    errors = [abs(r['G']/(u0+u1*r['wind'])-r['rise']) for r in rows]
    maximum = max(errors)
    equal(obj['maximum_absolute_residual_K'], str(maximum))
    equal(obj['maximal_rows'], [r['source_row'] for r, e in zip(rows, errors) if e == maximum])
    if delta is not None:
        assert maximum <= delta
    return len(rows)


def normal(cid, delta, box, lookup):
    if cid == 'axis:u0':
        return Q(-1), Q(0), Q(0)
    if cid == 'axis:u1':
        return Q(0), Q(-1), Q(0)
    if cid == 'box:u0':
        return Q(1), Q(0), Q(box['U0_upper'])
    if cid == 'box:u1':
        return Q(0), Q(1), Q(box['U1_upper'])
    prefix, text, side = cid.split(':')
    assert prefix == 'row' and str(int(text)) == text
    row = lookup[int(text)]
    assert not row['reasons'] and row['G'] > 0
    if side == 'lower':
        assert row['rise']+delta > 0
        return Q(-1), -row['wind'], -row['G']/(row['rise']+delta)
    assert side == 'upper' and row['rise']-delta > 0
    return Q(1), row['wind'], row['G']/(row['rise']-delta)


def check_query(obj, rows, box, lookup):
    delta = Q(obj['allowance_K'])
    assert delta >= 0
    if obj['status'] == 'FINITE_POSITIVE_WITNESS':
        return check_primal(obj, rows, delta), 0
    assert delta <= Q(box['seed_upper_K'])
    if obj['status'] == 'ROW_REFUTATION':
        equal(sorted(obj), sorted(['allowance_K', 'status', 'source_row', 'reason']))
        row = lookup[obj['source_row']]
        assert not row['reasons']
        if obj['reason'] == 'dark_residual_exceeds_allowance':
            assert row['G'] == 0 and abs(row['rise']) > delta
        else:
            equal(obj['reason'], 'positive_irradiance_requires_positive_rise')
            assert row['G'] > 0 and row['rise']+delta <= 0
        return 0, 0
    assert obj['status'] in ['GLOBAL_DUAL_REFUTATION', 'STRICT_U0_BOUNDARY_REFUTATION']
    equal(sorted(obj), sorted(['allowance_K', 'status', 'certificate']))
    proof = obj['certificate']
    equal(sorted(proof), sorted(['terms', 'weighted_rhs', 'weighted_normal']))
    assert 1 <= len(proof['terms']) <= 3
    assert len({t['constraint'] for t in proof['terms']}) == len(proof['terms'])
    total = [Q(0), Q(0), Q(0)]
    for term in proof['terms']:
        equal(sorted(term), ['constraint', 'weight'])
        weight = Q(term['weight'])
        assert isinstance(term['weight'], str) and str(weight) == term['weight']
        assert weight > 0
        coeff = normal(term['constraint'], delta, box, lookup)
        total = [t+weight*c for t, c in zip(total, coeff)]
    equal(proof['weighted_rhs'], str(total[2]))
    if obj['status'] == 'GLOBAL_DUAL_REFUTATION':
        equal(proof['weighted_normal'], [0, 0])
        assert total[:2] == [0, 0] and total[2] < 0
    else:
        equal(proof['weighted_normal'], [1, 0])
        assert total[:2] == [1, 0] and total[2] <= 0
    return 0, len(proof['terms'])


def verify(obj, csv_raw, protocol, pin):
    all_rows, intake = source_rows()
    equal(obj['intake'], intake)
    equal(intake, record.load(record.PARENT/'results/study.json')['intake'])
    rows = [r for r in all_rows if not r['reasons']]
    assert len(all_rows) == 3372 and len(rows) == 3146
    lookup = {r['source_row']: r for r in all_rows}
    fit = obj['compatibility']
    equal(sorted(fit), sorted(['seed_cards', 'derived_box', 'zero_query', 'bisections', 'registered_budget_queries',
                              'minimax_interval_K', 'upper_witness', 'finite_optimizer_attainment_claimed', 'unique_coefficients_claimed']))
    assert len(fit['seed_cards']) == len(protocol['seed_cards']) == 2
    primal_checks = 0
    for card, pair, old in zip(fit['seed_cards'], protocol['seed_cards'], record.load(record.PARENT/'results/study.json')['summaries']):
        equal([card['U0'], card['U1']], pair)
        primal_checks += check_primal(card, rows)
        equal(card['maximum_absolute_residual_K'], old['maximum_absolute_residual'])
    seed = min(fit['seed_cards'], key=lambda p: Q(p['maximum_absolute_residual_K']))
    upper = Q(seed['maximum_absolute_residual_K'])
    lower = Q(0)
    box = fit['derived_box']
    equal(sorted(box), sorted(['source_row', 'seed_upper_K', 'U0_upper', 'U1_upper']))
    equal(box['seed_upper_K'], str(upper))
    row = lookup[box['source_row']]
    assert not row['reasons'] and row['G'] > 0 and row['wind'] > 0 and row['rise'] > upper
    bound = row['G']/(row['rise']-upper)
    equal([box['U0_upper'], box['U1_upper']], [str(bound), str(bound/row['wind'])])
    candidates = [r for r in rows if r['G'] > 0 and r['wind'] > 0 and r['rise'] > upper]
    assert row == max(candidates, key=lambda r: (r['rise'], -r['source_row']))
    queries = [fit['zero_query']]+fit['bisections']+fit['registered_budget_queries']
    dual_terms = 0
    for query in queries:
        n, t = check_query(query, rows, box, lookup)
        primal_checks += n
        dual_terms += t
    equal(fit['zero_query']['allowance_K'], '0')
    upper_witness = seed
    if fit['zero_query']['status'] == 'FINITE_POSITIVE_WITNESS':
        assert not fit['bisections']
        upper = Q(0)
        upper_witness = {k: v for k, v in fit['zero_query'].items() if k != 'allowance_K'}
    for query in fit['bisections']:
        assert upper-lower > Q(protocol['bracket_width_K'])
        midpoint = (lower+upper)/2
        equal(query['allowance_K'], str(midpoint))
        if query['status'] == 'FINITE_POSITIVE_WITNESS':
            upper = midpoint
            upper_witness = {k: v for k, v in query.items() if k != 'allowance_K'}
        else:
            lower = midpoint
    assert len(fit['bisections']) <= protocol['maximum_bisections'] and upper-lower <= Q(protocol['bracket_width_K'])
    equal(fit['minimax_interval_K'], [str(lower), str(upper)])
    equal(fit['upper_witness'], upper_witness)
    equal([q['allowance_K'] for q in fit['registered_budget_queries']], protocol['registered_error_budgets_K'])
    equal(fit['finite_optimizer_attainment_claimed'], False)
    equal(fit['unique_coefficients_claimed'], False)
    counts = {'source_rows': len(all_rows), 'eligible_rows': len(rows), 'refused_rows': len(all_rows)-len(rows),
              'source_numeric_slots': intake['numeric_slots'], 'bisections': len(fit['bisections']), 'query_roles': len(queries),
              'query_statuses': dict(Counter(q['status'] for q in queries)), 'final_prediction_rows': len(rows)}
    equal(obj['counts'], counts)
    u0, u1 = [Q(fit['upper_witness'][k]) for k in ['U0', 'U1']]
    table = list(csv.DictReader(io.StringIO(csv_raw.decode())))
    assert len(table) == len(all_rows)
    for row, saved in zip(all_rows, table):
        valid = not row['reasons']
        prediction = row['air']+row['G']/(u0+u1*row['wind']) if valid else None
        expected = {'source_row': row['source_row'], 'label': row['label'], 'status': 'PAIRED' if valid else 'REFUSED',
                    'reasons': '|'.join(row['reasons']), 'Gpoa': row['G'], 'wind': row['wind'],
                    'air_temperature': row['air'], 'backside_temperature': row['observed'],
                    'upper_witness_prediction': prediction, 'upper_witness_residual_K': prediction-row['observed'] if valid else None}
        equal(saved, {k: '' if v is None else str(v) for k, v in expected.items()})
    expected_header = ','.join(table[0])+'\n'
    assert csv_raw.startswith(expected_header.encode())
    fixed = {'version': record.VERSION, 'status': 'COMPLETE_CONDITIONAL_MODEL_CLASS_PROOF', 'freeze_sha256': pin,
             'source_binding_sha256': record.sha(record.HERE/'source-binding.json'), 'intake': intake, 'counts': counts,
             'compatibility': fit, 'CSV_sha256': {'rows.csv': hashlib.sha256(csv_raw).hexdigest()},
             'units': protocol['units'], 'limits': protocol['limits'], 'fit_performed': True,
             'fit_scope': 'exploratory_exposed_sample_uniform_error', 'physical_parameter_identification': False,
             'physical_validation': False, 'independent_holdout': False, 'native_admission': False, 'energy_computed': False,
             'new_measurements': 0, 'operating_authority': 'none'}
    equal(obj, fixed)
    return {'status': 'PASS', 'version': record.VERSION, 'freeze_sha256': pin,
            'study_sha256': record.sha(record.HERE/'results/study.json'), 'counts': counts,
            'all_source_numeric_slots_reconstructed': 33720, 'exact_primal_scalar_checks': primal_checks,
            'dual_terms_reconstructed': dual_terms, 'final_CSV_rows_checked': len(table),
            'final_CSV_cells_checked': sum(len(r) for r in table), 'global_infimum_interval_K': fit['minimax_interval_K'],
            'primary_parser_clipper_or_search_imported': False, 'physical_validation': False}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256', required=True)
    cli.add_argument('--audit-sha256')
    args = cli.parse_args()
    protocol = record.checked(args.freeze_sha256)
    assert record.sha(record.HERE/'results/study.json') == args.study_sha256
    result = verify(record.load(record.HERE/'results/study.json'), (record.HERE/'results/rows.csv').read_bytes(), protocol, args.freeze_sha256)
    target = record.HERE/'results/audit.json'
    if args.mode == 'capture':
        record.write(target, result)
    else:
        assert args.audit_sha256 and record.sha(target) == args.audit_sha256
        assert target.read_bytes() == record.encoded(result)
    print(record.encoded(result).decode(), end='')


if __name__ == '__main__':
    main()
