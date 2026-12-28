"""Postcapture tables only; no new equilibrium fits or physical inference."""
import argparse
from collections import Counter
import csv
import io
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
OWNER = OUT.parents[3]
STAGE = OWNER/'successors/cooling-allocation-v1'
sys.path.insert(0, str(STAGE))
import common

FREEZE = 'd969ce81f2b33a4194c971125f7d5ef8e9298b27ed7c8e29aeaea765d4b8415a'
STUDY = 'ee6b333bb3468ad3c7a2cc4cbea4c0085df27d3e8d81b3b20bc15dd6b909532a'
AUDIT = '5abeb2c5ce77d914b2ed0bb445886e50b7a08237cb4aac21036075b03b219d91'


def csv_bytes(rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
    return stream.getvalue().encode()


def midpoint(values):
    return format(float(sum(values)/2), '.9g')


def analyze():
    common.checked(FREEZE)
    assert common.sha(STAGE/'results/study.json') == STUDY and common.sha(STAGE/'results/audit.json') == AUDIT
    study = common.load(STAGE/'results/study.json'); audit = common.load(STAGE/'results/audit.json')
    assert study['status'] == audit['status'] == 'PASS' and audit['study_sha256'] == STUDY
    rows = []; roots = []
    for row in study['rows']:
        c, o = row['case'], row['optimum']
        record = dict(c, endpoint=o['temperature_minimizing_endpoint'], DC_maximizers=o['DC_maximizers'])
        for label, values in [('min_front_K', o['continuous_min_front_K']),
                              ('balanced_minus_min_K', o['balanced_minus_min_front_K']),
                              ('max_minus_balanced_DC_W_m2', o['max_minus_balanced_DC_W_m2'])]:
            record[label+'_lower_exact'] = str(values[0]); record[label+'_upper_exact'] = str(values[1])
            record[label+'_midpoint_rounded9sig'] = midpoint(values)
        rows.append(record)
        for e in row['equilibria']:
            roots.append({'case_id': c['id'], 'front_share_exact': str(e['front_share']),
                          'front_lower_K_exact': str(e['box']['front_K'][0]), 'front_upper_K_exact': str(e['box']['front_K'][1]),
                          'rear_lower_K_exact': str(e['box']['rear_K'][0]), 'rear_upper_K_exact': str(e['box']['rear_K'][1]),
                          'DC_lower_W_m2_exact': str(e['DC_W_m2'][0]), 'DC_upper_W_m2_exact': str(e['DC_W_m2'][1])})
    by_light = []
    for G in common.load(STAGE/'inputs.json')['irradiance_W_m2']:
        subset = [r for r in study['rows'] if r['case']['G_W_m2'] == G]
        counts = Counter(r['optimum']['temperature_minimizing_endpoint'] for r in subset)
        biggest = max(subset, key=lambda r: sum(r['optimum']['max_minus_balanced_DC_W_m2']))
        by_light.append({'G_W_m2': G, 'front': counts['front'], 'rear': counts['rear'], 'unresolved': counts['unresolved'],
                         'largest_DC_gain_midpoint_rounded9sig': midpoint(biggest['optimum']['max_minus_balanced_DC_W_m2'])})
    biggest = max(study['rows'], key=lambda r: sum(r['optimum']['max_minus_balanced_DC_W_m2']))
    maximum_width = max(e['box']['front_K'][1]-e['box']['front_K'][0] for r in study['rows'] for e in r['equilibria'])
    payloads = {'cooling-allocation-cases.csv': csv_bytes(rows), 'cooling-allocation-equilibria.csv': csv_bytes(roots)}
    import hashlib
    analysis = {'version': common.VERSION, 'status': 'PASS', 'pins': {'freeze': FREEZE, 'study': STUDY, 'audit': AUDIT},
                'cases': len(rows), 'equilibria': len(roots), 'temperature_endpoint_counts': audit['temperature_endpoint_counts'],
                'by_irradiance': by_light, 'largest_DC_gain_postcapture_example': biggest,
                'exact_temperature_box_width_K': maximum_width,
                'all_balanced_temperature_gains_strictly_positive': all(r['optimum']['balanced_minus_min_front_K'][0] > 0 for r in study['rows']),
                'all_illuminated_DC_gains_strictly_positive': all(r['optimum']['max_minus_balanced_DC_W_m2'][0] > 0 for r in study['rows'] if r['case']['G_W_m2'] > 0),
                'zero_DC_night_cases': sum(r['optimum']['DC_maximizers'] == 'all_splits' for r in study['rows']),
                'CSV': {name: {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw), 'rows': len(rows) if name.endswith('cases.csv') else len(roots)} for name, raw in payloads.items()},
                'table_decimals_are_interval_midpoints_not_outward_rounded_bounds': True,
                'largest_example_selected_after_capture': True, 'physical_validation': False, 'net_AC_or_annual_gain': False,
                'hardware_feasibility': False, 'new_measurements': 0, 'operating_authority': 'none'}
    return analysis, rows, roots, payloads


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--check', action='store_true'); args = parser.parse_args()
    analysis, rows, roots, payloads = analyze()
    all_files = dict(payloads, **{'cooling-allocation-analysis.json': common.encoded(analysis)})
    for name, raw in all_files.items():
        path = OUT/name
        if args.check:
            assert path.read_bytes() == raw, name
        else:
            with path.open('xb') as stream:
                stream.write(raw)
    print({'status': 'PASS', 'cases': len(rows), 'equilibria': len(roots), 'CSV_cells': sum(map(len, rows))+sum(map(len, roots)),
           'by_irradiance': analysis['by_irradiance'], 'all_lit_DC_gains_positive': analysis['all_illuminated_DC_gains_strictly_positive']})


if __name__ == '__main__':
    main()
