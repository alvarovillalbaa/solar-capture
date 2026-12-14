"""Exact outward conditional electrical/cooling tables;no physical-yield claim."""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent; OWNER = Path(__file__).resolve().parents[4]; STAGE = OWNER/'successors/poa-mean-bridge-v1'
sys.path.insert(0, str(STAGE)); import record
FREEZE = '8277a48f4c2fc6da500c80462cfdac1c99263f42c183bfa184aca07f41357f0a'
ACQUISITION = 'bcc07b1593d00a20b760da34ed93f71e706428b6f3ac608a013fa17291e4ec63'
STUDY = 'e67b47576a8c0c3b7e8c415f96c19c369ad491944df779bba61066a37f2ec100'
AUDIT = 'ba83b281dd66af76955b9a9bdcaa0020640671ee3d46c35c18356daab6272c2c'


def csv_bytes(rows):
    stream = io.StringIO(newline=''); writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
    return stream.getvalue().encode()


def shown(q, upper=False):
    q = Q(q)*1000; n = -((-q.numerator)//q.denominator) if upper else q.numerator//q.denominator
    return str(n//1000)+'.'+str(n % 1000).zfill(3)


def display(pair):
    return '['+shown(Q(pair[0], 1000000000))+', '+shown(Q(pair[1], 1000000000), True)+']'


def flat(site, group):
    row = {'site_id': site, 'year': group['year']}
    if 'month' in group: row['month'] = group['month']
    row.update(status=group['status'], hours=group['hours'], failed_hours=group['failed_hours'],
               incident_POA_Wh_m2_exact=group['incident_POA_Wh_m2_exact'], certificate_sha256=group['certificate_sha256'],
               interior_clipping_peak_hours=group['interior_clipping_peak_hours'])
    for arm in ('baseline', 'cooling'):
        for quantity, pair in group['energy_microWh'][arm].items():
            for suffix, value in zip(('lo', 'hi'), pair): row[arm+'_'+quantity+'_microWh_'+suffix] = value
    for prefix, pair in [('paired_gain', group['paired_gain_microWh'])]+[('lambda'+str(i)+'_paired_gain', v) for i, v in enumerate(group['paired_endpoint_gain_microWh'])]:
        for suffix, value in zip(('lo', 'hi'), pair): row[prefix+'_microWh_'+suffix] = value
    return row


def analyze():
    record.checked(FREEZE)
    for name, pin in [('acquisition.json', ACQUISITION), ('study.json', STUDY), ('audit.json', AUDIT)]:
        assert record.sha(STAGE/'results'/name) == pin, name
    report = record.load(STAGE/'results/study.json'); audit = record.load(STAGE/'results/audit.json'); acq = record.load(STAGE/'results/acquisition.json')
    assert report['status'] == audit['status'] == acq['status'] == 'PASS'
    annual = []; monthly = []; sources = []; shown_rows = []
    for site, raw in zip(report['sites'], acq['rows'], strict=True):
        assert site['site_id'] == raw['site_id'] and record.sha(STAGE/raw['body']['path']) == raw['body']['sha256'] == site['raw_POA_sha256']
        for year in site['years']:
            annual.append(flat(site['site_id'], year))
            gain = year['paired_gain_microWh']; arms = year['energy_microWh']
            shown_rows.append({'site_id': site['site_id'], 'year': year['year'], 'hours': year['hours'],
                               'baseline_net_kWh': display(arms['baseline']['net_AC_W']), 'cooling_net_kWh': display(arms['cooling']['net_AC_W']),
                               'paired_gain_kWh': display(gain), 'lambda0_gain_kWh': display(year['paired_endpoint_gain_microWh'][0]),
                               'lambda1_gain_kWh': display(year['paired_endpoint_gain_microWh'][1]),
                               'conditional_gain_sign': 'STRICTLY_NEGATIVE' if gain[1] < 0 else 'STRICTLY_POSITIVE' if gain[0] > 0 else 'UNRESOLVED'})
            parts = [m for m in site['months'] if m['year'] == year['year']]
            assert len(parts) == 12 and year['hours'] == sum(m['hours'] for m in parts) == 8760
            assert Q(year['incident_POA_Wh_m2_exact']) == sum(Q(m['incident_POA_Wh_m2_exact']) for m in parts)
            for arm in arms:
                for key, pair in arms[arm].items():
                    for i in (0, 1): assert pair[i] == sum(m['energy_microWh'][arm][key][i] for m in parts)
            for i in (0, 1):
                assert gain[i] == sum(m['paired_gain_microWh'][i] for m in parts)
                for j in (0, 1): assert year['paired_endpoint_gain_microWh'][j][i] == sum(m['paired_endpoint_gain_microWh'][j][i] for m in parts)
                for control in year['paired_endpoint_gain_microWh']: assert gain[0] <= control[i] <= gain[1]
        monthly.extend(flat(site['site_id'], m) for m in site['months'])
        sources.append({'site_id': site['site_id'], 'hours': site['total']['hours'], 'raw_POA_bytes': raw['body']['bytes'], 'raw_POA_sha256': raw['body']['sha256'],
                        'raw_POA_path': str((STAGE/raw['body']['path']).relative_to(OWNER)), 'parent_horizontal_sha256': site['parent_horizontal_sha256'],
                        'certificate_sha256': site['total']['certificate_sha256'], 'interior_clipping_peak_hours': site['total']['interior_clipping_peak_hours'],
                        'time_basis': site['metadata']['time_basis'], 'new_empirical_holdout': False})
    tables = {'poa-bridge-years.csv': annual, 'poa-bridge-months.csv': monthly, 'poa-bridge-sources.csv': sources}
    payloads = {name: csv_bytes(rows) for name, rows in tables.items()}
    result = {'version': record.VERSION, 'status': 'PASS', 'pins': {'freeze.json': FREEZE, 'results/acquisition.json': ACQUISITION, 'results/study.json': STUDY, 'results/audit.json': AUDIT},
              'analyzer_sha256': record.sha(Path(__file__)), 'counts': report['counts'], 'independent_counts': audit['counts'], 'independent_math_counts': audit['exact_math_counts'],
              'display': shown_rows, 'conditional_gain_sign_counts': {sign: sum(r['conditional_gain_sign'] == sign for r in shown_rows) for sign in ('STRICTLY_NEGATIVE', 'UNRESOLVED', 'STRICTLY_POSITIVE')},
              'CSV': {name: {'rows': len(tables[name]), 'sha256': hashlib.sha256(raw).hexdigest()} for name, raw in payloads.items()},
              'raw_POA_bytes': acq['raw_bytes'], 'data_GETs': 3, 'automatic_retries': 0, 'legacy_API_changed': False,
              'scope': report['scope'], 'actual_subhourly_electricity_enclosed': False, 'new_primary_measurements': 0, 'empirical_PV_validation': False,
              'physical_cooling_parameters_identified': False, 'operating_authority': 'none'}
    return result, tables, payloads


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--check', action='store_true'); a = p.parse_args(); result, tables, payloads = analyze()
    if a.check:
        assert (OUT/'poa-bridge-analysis.json').read_bytes() == record.encoded(result)
        for name, raw in payloads.items(): assert (OUT/name).read_bytes() == raw, name
    else:
        record.write(OUT/'poa-bridge-analysis.json', result)
        for name, raw in payloads.items():
            with (OUT/name).open('xb') as stream: stream.write(raw)
    print({'status': 'PASS', 'counts': result['counts'], 'display': result['display']})
