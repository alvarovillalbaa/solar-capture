"""Capture once or exactly replay the entire exposed-cohort minimax proof."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import hashlib
import io
import record
import solver


def csv_bytes(rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows([{k: '' if v is None else str(v) for k, v in row.items()} for row in rows])
    return stream.getvalue().encode()


def analyze(protocol, pin):
    all_rows, intake = record.source_rows()
    rows = [r for r in all_rows if not r['reasons']]
    result = solver.search(rows, [tuple(map(Q, c)) for c in protocol['seed_cards']],
                           Q(protocol['bracket_width_K']), protocol['maximum_bisections'], protocol['registered_error_budgets_K'])
    old = record.load(record.PARENT/'results/study.json')
    assert [str(r['maximum_absolute_residual_K']) for r in result['seed_cards']] == [r['maximum_absolute_residual'] for r in old['summaries']]
    u0, u1 = [result['upper_witness'][k] for k in ['U0', 'U1']]
    points = []
    for row in all_rows:
        ok = not row['reasons']
        predicted = row['air']+row['G']/(u0+u1*row['wind']) if ok else None
        points.append({'source_row': row['source_row'], 'label': row['label'], 'status': 'PAIRED' if ok else 'REFUSED',
                       'reasons': '|'.join(row['reasons']), 'Gpoa': row['G'], 'wind': row['wind'],
                       'air_temperature': row['air'], 'backside_temperature': row['observed'],
                       'upper_witness_prediction': predicted,
                       'upper_witness_residual_K': predicted-row['observed'] if ok else None})
    raw = csv_bytes(points)
    queries = [result['zero_query']]+result['bisections']+result['registered_budget_queries']
    counts = {'source_rows': len(all_rows), 'eligible_rows': len(rows), 'refused_rows': len(all_rows)-len(rows),
              'source_numeric_slots': intake['numeric_slots'], 'bisections': len(result['bisections']),
              'query_roles': len(queries), 'query_statuses': dict(Counter(q['status'] for q in queries)),
              'final_prediction_rows': len(rows)}
    report = {'version': record.VERSION, 'status': 'COMPLETE_CONDITIONAL_MODEL_CLASS_PROOF',
              'freeze_sha256': pin, 'source_binding_sha256': record.sha(record.HERE/'source-binding.json'),
              'intake': intake, 'counts': counts, 'compatibility': result,
              'CSV_sha256': {'rows.csv': hashlib.sha256(raw).hexdigest()},
              'units': protocol['units'], 'limits': protocol['limits'],
              'fit_performed': True, 'fit_scope': 'exploratory_exposed_sample_uniform_error',
              'physical_parameter_identification': False, 'physical_validation': False,
              'independent_holdout': False, 'native_admission': False, 'energy_computed': False,
              'new_measurements': 0, 'operating_authority': 'none'}
    return report, raw


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256')
    args = cli.parse_args()
    protocol = record.checked(args.freeze_sha256)
    report, rows = analyze(protocol, args.freeze_sha256)
    folder = record.HERE/'results'
    if args.mode == 'capture':
        folder.mkdir()
        with (folder/'rows.csv').open('xb') as stream:
            stream.write(rows)
        record.write(folder/'study.json', report)
    else:
        assert args.study_sha256 and record.sha(folder/'study.json') == args.study_sha256
        assert (folder/'study.json').read_bytes() == record.encoded(report)
        assert (folder/'rows.csv').read_bytes() == rows
    print(record.encoded({'status': 'PASS', 'counts': report['counts'], 'minimax_interval_K': report['compatibility']['minimax_interval_K'],
                          'study_sha256': record.sha(folder/'study.json')}).decode(), end='')


if __name__ == '__main__':
    main()
