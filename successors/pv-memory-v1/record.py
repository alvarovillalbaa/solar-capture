"""Admit the pinned July source and retain every adjacent-row disposition."""
from collections import Counter
import csv
from datetime import datetime
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent/'pv-shape-v1.0.2'
VERSION = 'en01/pv-memory/1.0.0'
PINS = {
    'freeze.json': '0fd1ffb6e7fd8e7f57607f1264e85b9b9d7fc5948278bd51ca08400d00eb821e',
    'results/study.json': '4d545c4008ff2a330b95b34e1b6785428052ec4527c7bb7a2d5254f41d659f62',
    'results/audit.json': '2506b65ce566e2ede0a3db314f23dfce5fa7f65a8962e716398eb1553936ebb6',
}
spec = importlib.util.spec_from_file_location('_pv_memory_source', PARENT/'record.py')
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
sha, load, write, encoded, Row = old.sha, old.load, old.write, old.encoded, old.Row
FIELDS = ('Gpoa', 'wind', 'air_temperature', 'backside_temperature')


class Sample(NamedTuple):
    index: int
    point: tuple[Q, Q]
    current: Q
    previous: Q


def digest(value):
    return sha256(encoded(value)).hexdigest()


def checked(pin):
    assert sha(HERE/'freeze.json') == pin
    freeze = load(HERE/'freeze.json')
    assert freeze['version'] == VERSION and freeze['before_first_complete_matrix'] is True
    old.verify_files(HERE, freeze['files_sha256'])
    old.verify_files(OWNER, load(HERE/'source-binding.json')['owner_files'])
    p = load(HERE/'protocol.json')
    assert p['version'] == VERSION and p['source_rows'] == 3372 and p['source_eligible'] == 3146
    assert p['forcing_sides'] == ['left', 'right'] and p['families'] == ['nonnegative', 'joint_order']
    assert p['metrics'] == ['conditional', 'trace_relaxation'] and p['literal_step_seconds'] == 300
    return p


def parents():
    old.verify_files(PARENT, PINS)
    old.checked(PINS['freeze.json'])
    old.parent()
    source = load(PARENT/'results/study.json')
    audit = load(PARENT/'results/audit.json')
    assert source['status'] == audit['status'] == 'PASS' and audit['study_sha256'] == PINS['results/study.json']


def accepted_rows(p):
    with (old.FAIMAN/'results/rows.csv').open(newline='') as stream:
        rows = [Row(int(r['source_row']), r['label'], *(Q(r[k]) if r[k] else None for k in FIELDS),
                    tuple(r['reasons'].split('|')) if r['reasons'] else ())
                for r in csv.DictReader(stream)]
    assert len(rows) == p['source_rows'] and sum(not r.reasons for r in rows) == p['source_eligible']
    assert [r.source_row for r in rows] == list(range(len(rows)))
    assert all(r.G > 0 and r.wind >= 0 for r in rows if not r.reasons)
    return rows


def matrix(rows, seconds):
    times = [datetime.fromisoformat(r.label) for r in rows]
    ledger = [{'source_row': rows[0].source_row, 'source_reasons': rows[0].reasons, 'link_reasons': ['first']}]
    links = []
    for k, (left, right) in enumerate(zip(rows, rows[1:]), start=1):
        reasons = []
        if (times[k]-times[k-1]).total_seconds() != seconds:
            reasons.append('interval')
        if left.reasons or right.reasons:
            reasons.append('endpoint_refused')
        ledger.append({'source_row': right.source_row, 'source_reasons': right.reasons, 'link_reasons': reasons})
        if not reasons:
            links.append((left, right))
    return ledger, links


def samples(links, side):
    for left, right in links:
        force = left if side == 'left' else right
        yield Sample(right.source_row, (force.G, -force.wind),
                     right.backside-force.air, left.backside-force.air)


def counts(rows, ledger, links):
    reasons = Counter(why for row in ledger for why in row['link_reasons'])
    starts = {left.source_row for left, _ in links} - {right.source_row for _, right in links}
    included = {r.source_row for link in links for r in link}
    return {'literal_rows': len(rows), 'inherited_refused_rows': sum(bool(r.reasons) for r in rows),
            'adjacent_pairs': len(rows)-1, 'five_minute_links': len(links), 'linked_segments': len(starts),
            'admitted_isolated_rows': sum(not r.reasons and r.source_row not in included for r in rows),
            'link_refusal_reasons': dict(reasons)}


def header(pin, p):
    return {'version': VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'parent_pins': PINS,
            'limits': p['limits'], 'new_measurements': 0, 'physical_validation': False,
            'operating_authority': 'none'}
