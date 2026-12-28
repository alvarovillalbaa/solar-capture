"""Rebuild complete annual tables and bounded initial-state gain summaries."""
import argparse
from collections import Counter
import csv
from decimal import localcontext
from fractions import Fraction as Q
import io
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/thermal-chronology-v1'
OUT = OWNER/'docs/results/2026/11-20'
sys.path.insert(0, str(STAGE))
import chron_records as record
import chron_audit as domain

FREEZE = '02bec9858bd91b1325825ac921d4fb8c87e67643cd378120d775c9898f060701'


def shown(value, lower):
    scaled = Q(value)*1000000
    integer = scaled.numerator//scaled.denominator if lower else -((-scaled).numerator//(-scaled).denominator)
    return format(integer/1000000, '.6f')


def analyze():
    protocol = record.checked(FREEZE)
    report = record.load(STAGE/'results/study.json')
    audit = record.load(STAGE/'results/audit.json')
    assert audit['status'] == 'PASS' and audit['study_sha256'] == record.sha(STAGE/'results/study.json') and audit['freeze_sha256'] == FREEZE
    with localcontext() as context:
        context.prec = 45
        assert domain.verify(report, audit['reconstructed'], protocol, FREEZE) == audit['comparison']
    arm_rows, pair_rows, order_rows, grouped = [], [], [], {}
    guard_J = Q(str(protocol['presentation_guard_Wh_per_arm']))*3600
    for history in report['histories']:
        for year in history['years']:
            key = (history['site_id'], year['year'], history['heat_capacity_J_m2K'], history['optical_endpoint'], history['profile'])
            grouped.setdefault(key, {})[history['arm']] = year
            energies = list(map(lambda x: Q(str(x)), year['net_AC_J']))
            arm_rows.append({'site_id': key[0], 'year': key[1], 'capacity_J_m2K': key[2], 'optical_endpoint': key[3], 'profile': key[4], 'arm': history['arm'],
                'nominal_net_kWh': shown(energies[1]/3600000, True),
                'initial_range_with_display_guard_low_kWh': shown((energies[2]-guard_J)/3600000, True),
                'initial_range_with_display_guard_high_kWh': shown((energies[0]+guard_J)/3600000, False),
                'initial_energy_spread_Wh': float((energies[0]-energies[2])/3600),
                'nominal_terminal_storage_Wh': float(Q(str(year['storage_J'][1]))/3600),
                'nominal_start_C': year['initial_temperature_C'][1], 'nominal_end_C': year['final_temperature_C'][1],
                'source_hours': year['hours'], 'forcing_segments': year['segments']})
    signs = Counter()
    for key, arms in sorted(grouped.items()):
        assert set(arms) == {'baseline', 'cooling'}
        baseline, cooling = [list(map(lambda x: Q(str(x)), arms[a]['net_AC_J'])) for a in ['baseline', 'cooling']]
        low, high = cooling[2]-baseline[0]-2*guard_J, cooling[0]-baseline[2]+2*guard_J
        sign = 'POSITIVE' if low > 0 else 'NEGATIVE' if high < 0 else 'UNRESOLVED_AT_DISPLAY_GUARD'
        row = {'site_id': key[0], 'year': key[1], 'capacity_J_m2K': key[2], 'optical_endpoint': key[3], 'profile': key[4],
            'nominal_gain_kWh': shown((cooling[1]-baseline[1])/3600000, True),
            'initial_range_with_display_guard_low_kWh': shown(low/3600000, True),
            'initial_range_with_display_guard_high_kWh': shown(high/3600000, False), 'gain_sign': sign}
        pair_rows.append(row)
        signs[str(key[2])+':'+key[4]+':'+sign] += 1
    index = {(r['site_id'], r['year'], r['capacity_J_m2K'], r['optical_endpoint'], r['profile']): r for r in pair_rows}
    reversals = Counter()
    for key in sorted(k for k in grouped if k[-1] == 'constant'):
        basekey = key[:-1]
        constant = index[key]
        for kind in ['early_high', 'late_high']:
            pulse = index[basekey+(kind,)]
            if constant['gain_sign'] == 'NEGATIVE' and pulse['gain_sign'] == 'POSITIVE':
                reversals[str(key[2])+':'+kind] += 1
        early = grouped[basekey+('early_high',)]
        late = grouped[basekey+('late_high',)]
        early_gain = Q(str(early['cooling']['net_AC_J'][1]))-Q(str(early['baseline']['net_AC_J'][1]))
        late_gain = Q(str(late['cooling']['net_AC_J'][1]))-Q(str(late['baseline']['net_AC_J'][1]))
        order_rows.append({'site_id': key[0], 'year': key[1], 'capacity_J_m2K': key[2], 'optical_endpoint': key[3],
            'nominal_late_minus_early_gain_Wh': float((late_gain-early_gain)/3600),
            'early_sign': index[basekey+('early_high',)]['gain_sign'], 'late_sign': index[basekey+('late_high',)]['gain_sign']})
    assert (len(arm_rows), len(pair_rows), len(order_rows)) == (324, 162, 54)
    analysis = {'status': 'PASS', 'version': record.VERSION, 'freeze_sha256': FREEZE,
        'study_sha256': record.sha(STAGE/'results/study.json'), 'audit_sha256': record.sha(STAGE/'results/audit.json'),
        'summary': {'arm_years': len(arm_rows), 'paired_years': len(pair_rows), 'pulse_order_pairs': len(order_rows),
            'signs_by_capacity_profile': dict(sorted(signs.items())), 'negative_constant_positive_pulse': dict(sorted(reversals.items()))},
        'maximum_initial_energy_spread_Wh': max(r['initial_energy_spread_Wh'] for r in arm_rows),
        'annual_pairs': pair_rows, 'pulse_order_pairs': order_rows,
        'presentation_guard_Wh_per_arm': protocol['presentation_guard_Wh_per_arm'],
        'certified_numeric_or_physical_uncertainty_interval': False, 'physical_validation': False, 'limits': protocol['limits']}
    tables = {'thermal-chronology-energy.csv': arm_rows, 'thermal-chronology-gain.csv': pair_rows, 'thermal-chronology-order.csv': order_rows}
    payloads = {}
    for name, rows in tables.items():
        stream = io.StringIO(newline='')
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
        payloads[name] = stream.getvalue().encode()
    return analysis, tables, payloads


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    analysis, tables, payloads = analyze()
    payloads['thermal-chronology-analysis.json'] = record.encoded(analysis)
    for name, raw in payloads.items():
        path = OUT/name
        if args.check:
            assert path.read_bytes() == raw
        else:
            with path.open('xb') as stream:
                stream.write(raw)
    print({'status': 'PASS', 'summary': analysis['summary'], 'maximum_initial_energy_spread_Wh': analysis['maximum_initial_energy_spread_Wh']})


if __name__ == '__main__':
    main()
