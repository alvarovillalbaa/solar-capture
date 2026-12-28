"""Literal source rows and all explicit OOXML cells, without executing formulas."""
import csv
from datetime import datetime
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as E
import zipfile

HERE = Path(__file__).resolve().parent
MISSING = {'', 'NA', 'NaN', 'nan'}


def enc(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def number(token):
    if token in MISSING:
        return None
    if not re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?', token):
        raise ValueError('unknown numeric token:'+repr(token))
    return F(token)


def read_csv():
    protocol = json.loads((HERE/'protocol.json').read_bytes())
    with (HERE/'raw/2018_07.csv').open(newline='') as f:
        data = list(csv.reader(f, delimiter=';'))
    assert [n.strip() for n in data[0]] == protocol['raw_header']
    rows, tape, known, missing = [], hashlib.sha256(), 0, 0
    for i, r in enumerate(data[1:]):
        assert len(r) == 12
        at = datetime.strptime(r[0]+' '+r[1], '%d.%m.%Y %H:%M:%S')
        assert at.year == 2018 and at.month == 7
        values = {n: number(v.strip()) for n, v in zip(protocol['raw_header'][2:], r[2:], strict=True)}
        for name, token in zip(protocol['raw_header'][2:], r[2:], strict=True):
            value = values[name]
            known += value is not None
            missing += value is None
            tape.update(enc([i, name, token, str(value) if value is not None else None]))
        rows.append({'source_row': i, 'label': at.strftime('%Y-%m-%dT%H:%M:%S'), 'values': values})
    return rows, {'rows': len(rows), 'numeric_slots': 10*len(rows), 'numeric_values': known, 'missing_values': missing,
        'all_cell_tape_sha256': tape.hexdigest(), 'first_label': rows[0]['label'], 'last_label': rows[-1]['label'],
        'duplicate_labels': len(rows)-len({r['label'] for r in rows})}


def workbook():
    ns = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
    with zipfile.ZipFile(HERE/'raw/IEC61853_1-2.xlsx') as z:
        ss = [''.join(n.itertext()) for n in E.fromstring(z.read('xl/sharedStrings.xml'))]
        root = E.fromstring(z.read('xl/worksheets/sheet1.xml'))
    cells = []
    for cell in root.iter(ns+'c'):
        v, f = cell.find(ns+'v'), cell.find(ns+'f')
        raw = v.text if v is not None else None
        value = ss[int(raw)] if cell.get('t') == 's' and raw is not None else raw
        cells.append({'cell': cell.get('r'), 'type': cell.get('t'), 'raw': raw, 'value': value, 'formula': f.text if f is not None else None})
    lookup = {c['cell']: c for c in cells}
    assert len(lookup) == len(cells)
    assert lookup['B1']['value'] == 'mono-crystalline silicon'
    assert lookup['U7']['value'] == 'u0' and lookup['V7']['value'] == 'u1'
    assert lookup['U8']['value'] == '[Wm^-2 K^-1]' and lookup['V8']['value'] == '[W m^-3 s K^-1]'
    assert lookup['U9']['value'] == '29.84' and lookup['V9']['value'] == '3.44'
    return {'explicit_cells': len(cells), 'resolved_cell_tape_sha256': hashlib.sha256(enc(cells)).hexdigest(),
        'selected_thermal_cells': [lookup[n] for n in ['U7', 'V7', 'U8', 'V8', 'U9', 'V9']],
        'module_technology': lookup['B1']['value'], 'embedded_code_executed': False}
