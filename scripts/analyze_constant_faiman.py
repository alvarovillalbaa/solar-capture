"""Exact trial/support tables for the exposed-source global compatibility proof."""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/constant-faiman-v1'
READER = STAGE/'audit-v1.0.1'
OUT = OWNER/'docs/results/2026/11-21'
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(READER))
import record
import reader

PINS = {'freeze.json': '19966d4a23e7cc06a103206d32945632a53e0762e798966bb9b05fb45bbeeaa3',
        'results/study.json': '53d4ea0198fe6af0ad0eab6cfbcca756ff2af93752a8bdd0c0991429620c9446',
        'audit-v1.0.1/freeze.json': 'f6f1ad5175e2a4e1c5bcaf46ce20617c5e466ffdfde3100ef4165eb2b4608cca',
        'audit-v1.0.1/results/audit.json': '1f1bd0413155d0ae9debf6e107c818809cc1b3300b15a618e2f5f4238136d79e'}


def csv_bytes(rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows([{k: '' if v is None else str(v) for k, v in r.items()} for r in rows])
    return stream.getvalue().encode()


def out6(pair):
    a, b = map(Q, pair)
    n = 10**6
    ends = [a.numerator*n//a.denominator, -((-b.numerator*n)//b.denominator)]
    return [('−' if x < 0 else '')+str(abs(x)//n)+'.'+str(abs(x)%n).zfill(6) for x in ends]


def analyze():
    reader.checked(PINS['audit-v1.0.1/freeze.json'])
    assert all(record.sha(STAGE/n) == h for n, h in PINS.items())
    study = record.load(STAGE/'results/study.json')
    fit = study['compatibility']
    audit = reader.original_auditor()
    all_rows, _ = record.source_rows()
    lookup = {r['source_row']: r for r in all_rows}
    queries, supports = [], []
    roles = [('zero', 0, fit['zero_query'])]+[('bisection', i, q) for i, q in enumerate(fit['bisections'])]+[('budget', i, q) for i, q in enumerate(fit['registered_budget_queries'])]
    for phase, number, q in roles:
        qid = phase+':'+str(number)
        queries.append({'query_id': qid, 'phase': phase, 'allowance_K': q['allowance_K'], 'status': q['status'],
                        'U0': q.get('U0'), 'U1': q.get('U1'), 'maximum_residual_K': q.get('maximum_absolute_residual_K'),
                        'maximal_rows': '|'.join(map(str, q.get('maximal_rows', []))),
                        'dual_terms': len(q.get('certificate', {}).get('terms', [])),
                        'weighted_rhs': q.get('certificate', {}).get('weighted_rhs'),
                        'row_refutation': q.get('source_row'), 'reason': q.get('reason')})
        entries = q.get('certificate', {}).get('terms', [])
        if q['status'] == 'ROW_REFUTATION':
            entries = [{'constraint': 'row:'+str(q['source_row'])+':direct', 'weight': None}]
        for entry in entries:
            cid = entry['constraint']
            rid = int(cid.split(':')[1]) if cid.startswith('row:') else fit['derived_box']['source_row'] if cid.startswith('box:') else None
            row = lookup[rid] if rid is not None else {}
            normal = audit.normal(cid, Q(q['allowance_K']), fit['derived_box'], lookup) if not cid.endswith(':direct') else [None]*3
            supports.append({'query_id': qid, 'allowance_K': q['allowance_K'], 'status': q['status'], 'constraint': cid,
                             'weight': entry['weight'], 'normal_U0': normal[0], 'normal_U1': normal[1], 'rhs': normal[2],
                             'source_row': rid, 'label': row.get('label'), 'Gpoa': row.get('G'), 'wind': row.get('wind'),
                             'observed_rise_K': row.get('rise'), 'air_temperature': row.get('air'),
                             'backside_temperature': row.get('observed')})
    tables = {'pv-classfit-queries.csv': queries, 'pv-classfit-supports.csv': supports}
    payloads = {n: csv_bytes(rows) for n, rows in tables.items()}
    raw_rows = (STAGE/'results/rows.csv').read_bytes()
    final_table = list(csv.DictReader(io.StringIO(raw_rows.decode())))
    stats = {n: {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw), 'rows': len(tables[n]),
                 'cells': sum(len(r) for r in tables[n])} for n, raw in payloads.items()}
    stats['source-final-rows.csv'] = {'path': 'successors/constant-faiman-v1/results/rows.csv',
                                     'sha256': record.sha(STAGE/'results/rows.csv'), 'bytes': len(raw_rows),
                                     'rows': len(final_table), 'cells': sum(len(r) for r in final_table)}
    final_lower = next(q for q in reversed(fit['bisections']) if q['status'] != 'FINITE_POSITIVE_WITNESS')
    source_ids = sorted({int(t['constraint'].split(':')[1]) for t in final_lower['certificate']['terms'] if t['constraint'].startswith('row:')})
    result = {'status': 'PASS', 'version': record.VERSION, 'reader_version': reader.VERSION, 'pins': PINS,
              'counts': study['counts'], 'minimax_interval_K': fit['minimax_interval_K'],
              'minimax_interval_K_out6': out6(fit['minimax_interval_K']),
              'finite_upper_witness': fit['upper_witness'],
              'final_lower_support_source_rows': [record.pack(lookup[i]) for i in source_ids],
              'registered_budget_statuses': [{'allowance_K': q['allowance_K'], 'status': q['status']} for q in fit['registered_budget_queries']],
              'CSV': stats, 'CSV_rows': sum(v['rows'] for v in stats.values()), 'CSV_cells': sum(v['cells'] for v in stats.values()),
              'first_literal_spelling_refusal_retained': True, 'source_dataset_count': 1,
              'physical_parameter_identification': False, 'physical_validation': False, 'independent_holdout': False,
              'native_admission': False, 'energy_computed': False, 'recovered_laptop_data_inspected_or_merged': False}
    return result, payloads


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    result, payloads = analyze()
    payloads['pv-classfit-analysis.json'] = record.encoded(result)
    for name, raw in payloads.items():
        if args.check:
            assert (OUT/name).read_bytes() == raw, name
        else:
            with (OUT/name).open('xb') as stream:
                stream.write(raw)
    print(record.encoded({'status': 'PASS', 'interval': result['minimax_interval_K_out6'], 'CSV_rows': result['CSV_rows'], 'CSV_cells': result['CSV_cells']}).decode(), end='')


if __name__ == '__main__':
    main()
