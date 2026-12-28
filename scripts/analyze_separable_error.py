"""Source-wide exact tables and a labelled posthoc rectangle diagnostic."""
import argparse
import csv
from fractions import Fraction as Q
import io
from itertools import combinations
from pathlib import Path
import sys
OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER / 'successors/separable-error-v1'
OUT = OWNER / 'docs/results/2026/11-19'
sys.path.insert(0, str(STAGE))
import records
FREEZE = '989f5173f7e5f110e32485e3770270833867238b12f9e96c077c9fa04c64b055'
STUDY = '8b0b21b19341d269ae5a6225f996513361eac2f645c7eb01a87d881e694ebc31'
AUDIT = 'b621207a5fe70cb61d4334f8912ff1eacc03b784e7c502872529b006a59c3eaf'


def outward(value, places=9):
    v = Q(value)
    scale = 10 ** places
    lo = v.numerator * scale // v.denominator
    hi = -((-v.numerator * scale) // v.denominator)
    def show(n):
        return ('-' if n < 0 else '') + str(abs(n) // scale) + '.' + str(abs(n) % scale).zfill(places)
    return show(lo), show(hi)


def rectangle_diagnostic(rows, eta):
    lookup = {(r['G'], r['T']): r for r in rows}
    cap = ((1 + eta) / (1 - eta)) ** 2
    result = []
    for g0, g1 in combinations(sorted({r['G'] for r in rows}), 2):
        for t0, t1 in combinations(sorted({r['T'] for r in rows}), 2):
            coords = [(g0, t0), (g1, t1), (g0, t1), (g1, t0)]
            if all(c in lookup for c in coords):
                a, b, c, d = [lookup[key] for key in coords]
                ratio = a['P'] * b['P'] / (c['P'] * d['P'])
                result.append({'source_rows': ','.join(str(lookup[key]['source_row']) for key in coords),
                               'G_low': str(g0), 'G_high': str(g1), 'T_low': str(t0), 'T_high': str(t1),
                               'cross_ratio_exact': str(ratio), 'lower_allowance_exact': str(eta),
                               'individually_feasible_at_global_lower': 1 / cap <= ratio <= cap})
    return result


def analyze():
    records.checked(FREEZE)
    assert records.sha(STAGE / 'results/study.json') == STUDY and records.sha(STAGE / 'results/audit.json') == AUDIT
    study = records.load(STAGE / 'results/study.json')
    sources = {m['module']: m for m in records.source(independent=True)}
    module_rows, budget_rows, fit_rows, cycle_rows, rectangles = [], [], [], [], []
    for m in study['modules']:
        source = sources[m['module']]
        lo, hi = map(Q, m['minimum']['relative_minimum_interval'])
        lower = outward(100 * lo)[0]
        upper = outward(100 * hi)[1]
        diagnostic = rectangle_diagnostic(source['rows'], lo)
        rectangles.extend(dict(module=m['module'], **r) for r in diagnostic)
        module_rows.append({'module': m['module'], 'minimum_relative_lower_exact': str(lo), 'minimum_relative_upper_exact': str(hi),
                            'minimum_percent_lower': lower, 'minimum_percent_upper': upper,
                            'lower_cycle_edges': len(m['minimum']['lower_infeasibility']['cycle']),
                            'complete_rectangles': len(diagnostic),
                            'individually_feasible_rectangles_at_lower': sum(r['individually_feasible_at_global_lower'] for r in diagnostic),
                            'source_technology': m['source_technology'], 'source_note_scope_view': m['source_note_scope_view']})
        potential = {k: Q(v) for k, v in m['minimum']['upper_feasibility']['positive_potentials'].items()}
        scale = Q(m['normalization_power_W'])
        for r in source['rows']:
            fit = scale * potential['G:' + str(r['G'])] / potential['T:' + str(r['T'])]
            correction = fit / r['P'] - 1
            assert abs(correction) <= hi
            fit_rows.append({'module': m['module'], 'source_row': r['source_row'], 'G_W_m2': str(r['G']), 'T_C': str(r['T']),
                             'printed_power_W': str(r['P']), 'feasible_fit_power_W_exact': str(fit),
                             'relative_correction_exact': str(correction), 'upper_allowance_exact': str(hi)})
        for cert in m['budget_certificates']:
            budget_rows.append({'module': m['module'], 'relative_allowance_exact': cert['relative_allowance'], 'status': cert['status'],
                                'certificate_kind': 'positive_potentials' if cert['status'] == 'SEPARABLE_WITHIN_BOX' else 'negative_cycle',
                                'source_note_scope_view': m['source_note_scope_view']})
        certificates = [('minimum_lower', m['minimum']['lower_infeasibility'])] + [('budget_' + str(c['relative_allowance']), c) for c in m['budget_certificates'] if c['status'] == 'NO_SEPARABLE_FIT_IN_BOX']
        for role, cert in certificates:
            for i, edge in enumerate(cert['cycle']):
                cycle_rows.append({'module': m['module'], 'role': role, 'allowance_exact': cert['relative_allowance'],
                                   'edge_index': i, **edge, 'cycle_multiplier_exact': cert['cycle_multiplier']})
    summaries = []
    for eta in records.load(STAGE / 'inputs.json')['relative_allowances']:
        rows = [r for r in budget_rows if Q(r['relative_allowance_exact']) == Q(eta)]
        summaries.append({'relative_allowance': eta, 'modules': len(rows),
                          'compatible': sum(r['status'] == 'SEPARABLE_WITHIN_BOX' for r in rows),
                          'incompatible': sum(r['status'] == 'NO_SEPARABLE_FIT_IN_BOX' for r in rows)})
    tables = {'separable-error-modules.csv': module_rows, 'separable-error-budgets.csv': budget_rows,
              'separable-error-feasible-points.csv': fit_rows, 'separable-error-cycles.csv': cycle_rows,
              'separable-error-rectangles.csv': rectangles}
    payloads = {}
    for name, rows in tables.items():
        stream = io.StringIO(newline='')
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
        payloads[name] = stream.getvalue().encode()
    six = [r['module'] for r in module_rows if r['lower_cycle_edges'] == 6 and r['complete_rectangles'] == r['individually_feasible_rectangles_at_lower']]
    analysis = {'version': records.VERSION, 'status': 'PASS', 'freeze_sha256': FREEZE, 'study_sha256': STUDY, 'audit_sha256': AUDIT,
                'counts': study['counts'], 'summaries': summaries, 'module_summary': module_rows,
                'posthoc_all_rectangle_diagnostic': True, 'source_matrices_with_feasible_rectangles_but_global_lower_refusal': six,
                'CSV_rows': {k: len(v) for k, v in tables.items()},
                'physical_uncertainty_coverage_verified': False, 'native_DC_model_admitted_or_changed': False, 'physical_validation': False}
    return analysis, tables, payloads


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    args = p.parse_args()
    result, tables, raw = analyze()
    raw['separable-error-analysis.json'] = records.encoded(result)
    for name, data in raw.items():
        if args.check:
            assert (OUT / name).read_bytes() == data
        else:
            with (OUT / name).open('xb') as f:
                f.write(data)
    print({'status': 'PASS', 'CSV_rows': sum(map(len, tables.values())), 'summaries': result['summaries'],
           'posthoc_six_cycle_cases': result['source_matrices_with_feasible_rectangles_but_global_lower_refusal']})
