"""Outward display readbacks from frozen sample evidence; no refitting."""
import csv
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/measured-module-intake-v1'
OUT = OWNER/'docs/results/2026/11-21'
PINS = {'freeze.json': '8ab813aae77b19d4331ccbd90958b9b23a8b365192a301127f607c1db407e91a',
    'results/study.json': '055b7a17ec652c4e94de9152a03db67cd00a02ef88c40236987fa29682907e25',
    'results/audit.json': '579091990e4c63d3c8367a34d90996b8e077becb788dae0d05ad718027abedaa'}


def enc(v):
    return (json.dumps(v, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def outward(a, b=None, digits=6):
    a, b = F(a), F(a if b is None else b)
    scale = 10**digits
    lo = a.numerator*scale//a.denominator
    hi = -((-b.numerator*scale)//b.denominator)
    def label(n):
        value = abs(n)
        return ('-' if n < 0 else '')+str(value//scale)+'.'+str(value%scale).zfill(digits)
    result = [label(lo), label(hi)]
    assert F(result[0]) <= a <= b <= F(result[1])
    return result


def analyze():
    assert all(sha(STAGE/n) == h for n, h in PINS.items())
    d = json.loads((STAGE/'results/study.json').read_bytes())
    groups = list(csv.DictReader((STAGE/'results/groups.csv').open(newline='')))
    points = list(csv.DictReader((STAGE/'results/rows.csv').open(newline='')))
    result = {'status': 'PASS', 'scientific_pins': PINS, 'intake': d['intake'], 'counts': d['counts'], 'arms': []}
    for s in d['summaries']:
        label = s['arm']
        subset = [g for g in groups if g['arm'] == label]
        complete = [g for g in subset if g['complete_nominal_sample_grid'] == 'True']
        def subset_stats(values):
            ds = [F(g['aggregation_delta']) for g in values]
            lower, upper = min(ds), max(ds)
            return {'groups': len(ds), 'positive': sum(x > 0 for x in ds), 'negative': sum(x < 0 for x in ds), 'zero': sum(x == 0 for x in ds),
                'minimum_delta_box': outward(lower), 'maximum_delta_box': outward(upper)}
        reasons = {}
        for r in points:
            if r['arm'] == label and r['status'] == 'REFUSED':
                reasons[r['reasons']] = reasons.get(r['reasons'], 0)+1
        result['arms'].append({'arm': label, 'U0': s['U0'], 'U1': s['U1'],
            'paired_rows': s['paired_rows'], 'refused_rows': s['refused_rows'],
            'bias_box_K': outward(*s['bias_box']), 'MAE_box_K': outward(*s['MAE_box']), 'RMSE_box_K': outward(*s['RMSE_box']),
            'maximum_absolute_residual_box_K': outward(s['maximum_absolute_residual']),
            'all_observed_groups': subset_stats(subset), 'complete_nominal_grid_groups': subset_stats(complete), 'refusal_reasons': reasons})
    result.update(CSV_rows=len(points)+len(groups), CSV_cells=sum(len(r) for r in points+groups),
        workbook_explicit_cells=d['workbook']['explicit_cells'], source_body_bytes=sum(p.stat().st_size for p in (STAGE/'raw').iterdir()),
        physical_validation=False, native_admission=False, time_mean_or_energy_claim=False)
    return result


if __name__ == '__main__':
    result = analyze()
    target = OUT/'pv-measured-source-analysis.json'
    if '--check' in sys.argv:
        assert target.read_bytes() == enc(result)
    else:
        with target.open('xb') as f:
            f.write(enc(result))
    print(json.dumps(result))
