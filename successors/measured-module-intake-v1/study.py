"""Complete registered module-month diagnostics, with all source rows retained."""
import csv
from fractions import Fraction as F
import hashlib
import io
import json
from pathlib import Path
import sys
import model
import source

HERE = source.HERE


def pack(value):
    if isinstance(value, F):
        return str(value)
    if isinstance(value, dict):
        return {k: pack(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [pack(v) for v in value]
    return value


def csv_bytes(rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows([{k: '' if v is None else str(v) for k, v in row.items()} for row in rows])
    return stream.getvalue().encode()


def analyze():
    p = json.loads((HERE/'protocol.json').read_bytes())
    records, intake = source.read_csv()
    workbook = source.workbook()
    points, groups, summaries = [], [], []
    for arm in p['models']:
        a, b = F(arm['U0']), F(arm['U1'])
        errors, hourly, eligible = [], {}, 0
        for r in records:
            v = r['values']
            reasons = []
            for name in ['Tbom', 'AIR_TEMP', 'Gpoa', 'WIND_SPEED']:
                if v[name] is None:
                    reasons.append('missing:'+name)
            if v['Gpoa'] is not None and v['Gpoa'] < 0:
                reasons.append('negative:irradiance')
            if v['WIND_SPEED'] is not None and v['WIND_SPEED'] < 0:
                reasons.append('negative:wind')
            predicted = error = None
            if not reasons:
                predicted = model.predict(v['AIR_TEMP'], v['Gpoa'], v['WIND_SPEED'], a, b)
                error = predicted-v['Tbom']
                errors.append(error)
                hourly.setdefault(r['label'][:13], []).append(r)
                eligible += 1
            points.append({'arm': arm['id'], 'source_row': r['source_row'], 'label': r['label'],
                'status': 'PAIRED' if not reasons else 'REFUSED', 'reasons': '|'.join(reasons),
                'predicted': predicted, 'residual': error})
        for label, rs in hourly.items():
            result = model.group([r['values'] for r in rs], a, b)
            minute_labels = [r['label'][14:] for r in rs]
            complete = len(rs) == 12 and set(minute_labels) == {str(m).zfill(2)+':00' for m in range(0, 60, 5)}
            groups.append({'arm': arm['id'], 'label': label, 'samples': len(rs),
                'complete_nominal_sample_grid': complete, **result})
        n = len(errors)
        assert n
        mse = model.mean_box([e*e for e in errors])
        summaries.append({'arm': arm['id'], 'U0': str(a), 'U1': str(b), 'scheduled_rows': len(records),
            'paired_rows': n, 'refused_rows': len(records)-n, 'bias_box': model.mean_box(errors),
            'MAE_box': model.mean_box(list(map(abs, errors))), 'MSE_box': mse,
            'RMSE_box': [model.sqrt_box(F(mse[0]))[0], model.sqrt_box(F(mse[1]))[1]],
            'maximum_absolute_residual': max(map(abs, errors))})
    rows_csv, groups_csv = csv_bytes(points), csv_bytes(groups)
    result = {'status': 'PASS', 'version': p['version'], 'protocol_sha256': source.sha(HERE/'protocol.json'),
        'source_sha256': {str(f.relative_to(HERE)): source.sha(f) for f in sorted((HERE/'raw').iterdir()) if f.is_file()},
        'intake': intake, 'workbook': workbook, 'summaries': summaries,
        'counts': {'point_roles': len(points), 'paired_point_roles': sum(x['status'] == 'PAIRED' for x in points),
            'refused_point_roles': sum(x['status'] == 'REFUSED' for x in points), 'hour_groups': len(groups),
            'complete_nominal_groups': sum(x['complete_nominal_sample_grid'] for x in groups),
            'positive_aggregation_deltas': sum(x['aggregation_delta'] > 0 for x in groups),
            'negative_aggregation_deltas': sum(x['aggregation_delta'] < 0 for x in groups),
            'zero_aggregation_deltas': sum(x['aggregation_delta'] == 0 for x in groups)},
        'CSV_sha256': {'rows.csv': hashlib.sha256(rows_csv).hexdigest(), 'groups.csv': hashlib.sha256(groups_csv).hexdigest()},
        'limits': p['limits'], 'unit_interpretation': p['units'], 'fit_performed': False,
        'UTC_mapping_established': False, 'interval_mean_semantics_established': False, 'energy_computed': False,
        'physical_validation': False, 'native_admission': False, 'independent_holdout': False}
    return pack(result), {'rows.csv': rows_csv, 'groups.csv': groups_csv}


if __name__ == '__main__':
    result, tables = analyze()
    target = HERE/'results'
    if '--check' in sys.argv:
        assert (target/'study.json').read_bytes() == source.enc(result)
        assert all((target/n).read_bytes() == body for n, body in tables.items())
    else:
        target.mkdir()
        for name, body in dict(tables, **{'study.json': source.enc(result)}).items():
            with (target/name).open('xb') as f:
                f.write(body)
    print(json.dumps({'status': 'PASS', 'study_sha256': source.sha(target/'study.json'), 'intake': result['intake'], 'counts': result['counts']}))
