"""Separate source parser, Decimal cohort bounds and direct sample identities."""
import csv
from datetime import datetime
from decimal import Decimal, localcontext, ROUND_FLOOR, ROUND_CEILING
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import sys
from xml.dom import minidom
import zipfile

HERE = Path(__file__).resolve().parent


def enc(v):
    return (json.dumps(v, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p):
    return json.loads(p.read_bytes())


def rational(token):
    if token.strip() in ['', 'NA', 'NaN', 'nan']:
        return None
    d = Decimal(token)
    assert d.is_finite()
    return F(*d.as_integer_ratio())


def cohort_bounds(values):
    bounds = []
    for rounding in [ROUND_FLOOR, ROUND_CEILING]:
        with localcontext() as context:
            context.prec, context.rounding = 96, rounding
            total = Decimal(0)
            for x in values:
                total += Decimal(x.numerator)/Decimal(x.denominator)
            bounds.append(F(*(total/len(values)).as_integer_ratio()))
    return bounds


def verify(report):
    p = load(HERE/'protocol.json')
    assert report['protocol_sha256'] == sha(HERE/'protocol.json') and report['version'] == p['version'] and report['status'] == 'PASS'
    assert report['limits'] == p['limits'] and report['unit_interpretation'] == p['units']
    assert all(report[k] is False for k in ['fit_performed', 'UTC_mapping_established', 'interval_mean_semantics_established',
        'energy_computed', 'physical_validation', 'native_admission', 'independent_holdout'])
    assert report['source_sha256'] == {str(f.relative_to(HERE)): sha(f) for f in sorted((HERE/'raw').iterdir()) if f.is_file()}
    with (HERE/'raw/2018_07.csv').open(newline='') as f:
        reader = csv.reader(f, delimiter=';')
        header, values = next(reader), list(reader)
    assert [h.strip() for h in header] == p['raw_header']
    tape, points, known, missing = hashlib.sha256(), [], 0, 0
    for i, row in enumerate(values):
        stamp = datetime.strptime(row[0]+' '+row[1], '%d.%m.%Y %H:%M:%S').isoformat()
        numbers = {}
        for name, token in zip(p['raw_header'][2:], row[2:], strict=True):
            v = rational(token)
            numbers[name] = v
            known += v is not None
            missing += v is None
            tape.update(enc([i, name, token, str(v) if v is not None else None]))
        points.append((stamp, numbers))
    assert report['intake'] == {'rows': len(points), 'numeric_slots': 10*len(points), 'numeric_values': known,
        'missing_values': missing, 'all_cell_tape_sha256': tape.hexdigest(), 'first_label': points[0][0],
        'last_label': points[-1][0], 'duplicate_labels': len(points)-len(set(s for s, _ in points))}
    # Independent DOM reconstruction of every explicit worksheet cell.
    with zipfile.ZipFile(HERE/'raw/IEC61853_1-2.xlsx') as z:
        strings = minidom.parseString(z.read('xl/sharedStrings.xml'))
        sheet = minidom.parseString(z.read('xl/worksheets/sheet1.xml'))
    text = lambda node: ''.join(t.firstChild.data if t.firstChild else '' for t in node.getElementsByTagName('t'))
    ss = [text(n) for n in strings.getElementsByTagName('si')]
    cells = []
    for cell in sheet.getElementsByTagName('c'):
        vs, fs = cell.getElementsByTagName('v'), cell.getElementsByTagName('f')
        raw = vs[0].firstChild.data if vs and vs[0].firstChild else None
        typ = cell.getAttribute('t') if cell.hasAttribute('t') else None
        cells.append({'cell': cell.getAttribute('r'), 'type': typ, 'raw': raw,
            'value': ss[int(raw)] if typ == 's' and raw is not None else raw,
            'formula': fs[0].firstChild.data if fs and fs[0].firstChild else None})
    bycell = {c['cell']: c for c in cells}
    assert report['workbook'] == {'explicit_cells': len(cells), 'resolved_cell_tape_sha256': hashlib.sha256(enc(cells)).hexdigest(),
        'selected_thermal_cells': [bycell[n] for n in ['U7', 'V7', 'U8', 'V8', 'U9', 'V9']],
        'module_technology': bycell['B1']['value'], 'embedded_code_executed': False}
    with (HERE/'results/rows.csv').open(newline='') as f:
        row_table = list(csv.DictReader(f))
    with (HERE/'results/groups.csv').open(newline='') as f:
        group_table = list(csv.DictReader(f))
    assert len(row_table) == len(points)*2
    groups, paired = [], 0
    assert len(report['summaries']) == 2
    for arm_index, (arm, summary) in enumerate(zip(p['models'], report['summaries'], strict=True)):
        a, b = F(arm['U0']), F(arm['U1'])
        errors, byhour = [], {}
        for i, (stamp, v) in enumerate(points):
            r = row_table[arm_index*len(points)+i]
            reasons = ['missing:'+n for n in ['Tbom', 'AIR_TEMP', 'Gpoa', 'WIND_SPEED'] if v[n] is None]
            if v['Gpoa'] is not None and v['Gpoa'] < 0:
                reasons.append('negative:irradiance')
            if v['WIND_SPEED'] is not None and v['WIND_SPEED'] < 0:
                reasons.append('negative:wind')
            assert r['arm'] == arm['id'] and int(r['source_row']) == i and r['label'] == stamp and r['reasons'] == '|'.join(reasons)
            if reasons:
                assert r['status'] == 'REFUSED' and r['predicted'] == r['residual'] == ''
            else:
                pred = v['AIR_TEMP']+v['Gpoa']/(a+b*v['WIND_SPEED'])
                error = pred-v['Tbom']
                assert r['status'] == 'PAIRED' and F(r['predicted']) == pred and F(r['residual']) == error
                errors.append(error)
                byhour.setdefault(stamp[:13], []).append((stamp, v, pred))
        assert summary['arm'] == arm['id'] and summary['U0'] == str(a) and summary['U1'] == str(b)
        assert summary['scheduled_rows'] == len(points) and summary['paired_rows'] == len(errors) and summary['refused_rows'] == len(points)-len(errors)
        for key, vals in [('bias_box', errors), ('MAE_box', list(map(abs, errors))), ('MSE_box', [e*e for e in errors])]:
            lower, upper = map(F, summary[key])
            direct_lower, direct_upper = cohort_bounds(vals)
            assert lower <= direct_lower <= direct_upper <= upper and upper-lower <= F(1, 1 << 80)
        lo, hi = map(F, summary['RMSE_box'])
        ml, mh = map(F, summary['MSE_box'])
        assert lo*lo <= ml <= mh <= hi*hi and hi-lo <= F(2, 10**9)
        assert F(summary['maximum_absolute_residual']) == max(map(abs, errors))
        paired += len(errors)
        for label, rs in byhour.items():
            n = len(rs)
            mean = lambda seq: sum(seq, F(0))/n
            gs = [v['Gpoa'] for _, v, _ in rs]
            ds = [a+b*v['WIND_SPEED'] for _, v, _ in rs]
            mg, md, inv = mean(gs), mean(ds), mean([1/d for d in ds])
            point = mean([pred for _, _, pred in rs])
            atmeans = mean([v['AIR_TEMP'] for _, v, _ in rs])+mg/md
            jensen = mg*(inv-1/md)
            cov = mean([(g-mg)*(1/d-inv) for g, d in zip(gs, ds)])
            assert jensen >= 0 and point-atmeans == jensen+cov
            complete = len(rs) == 12 and {stamp[14:] for stamp, _, _ in rs} == {str(m).zfill(2)+':00' for m in range(0, 60, 5)}
            groups.append({'arm': arm['id'], 'label': label, 'samples': str(n), 'complete_nominal_sample_grid': str(complete),
                'point_mean': str(point), 'at_sample_means': str(atmeans), 'aggregation_delta': str(point-atmeans),
                'Jensen_component': str(jensen), 'covariance_component': str(cov)})
    assert group_table == groups
    assert report['counts'] == {'point_roles': len(row_table), 'paired_point_roles': paired, 'refused_point_roles': len(row_table)-paired,
        'hour_groups': len(groups), 'complete_nominal_groups': sum(g['complete_nominal_sample_grid'] == 'True' for g in groups),
        'positive_aggregation_deltas': sum(F(g['aggregation_delta']) > 0 for g in groups),
        'negative_aggregation_deltas': sum(F(g['aggregation_delta']) < 0 for g in groups), 'zero_aggregation_deltas': sum(F(g['aggregation_delta']) == 0 for g in groups)}
    assert report['CSV_sha256'] == {n: sha(HERE/'results'/n) for n in ['rows.csv', 'groups.csv']}
    return {'status': 'PASS', 'point_roles_reconstructed': len(row_table), 'numeric_slots_reconstructed': known+missing,
        'workbook_cells_reconstructed': len(cells), 'group_identities_checked': len(groups),
        'primary_source_or_model_imported': False, 'Decimal_summary_precision': 96, 'physical_validation': False}


if __name__ == '__main__':
    result = verify(load(HERE/'results/study.json'))
    path = HERE/'results/audit.json'
    if '--check' in sys.argv:
        assert path.read_bytes() == enc(result)
    else:
        with path.open('xb') as f:
            f.write(enc(result))
    print(json.dumps(result))
