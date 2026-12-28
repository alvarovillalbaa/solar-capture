"""Check exact source identity and reproduce the accepted five-minute links."""

from hashlib import sha256
import importlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent/'pv-memory-v1'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def checked(pin):
    path = HERE/'freeze.json'
    if digest(path) != pin:
        raise ValueError('frozen study digest mismatch')
    freeze = load(path)
    for base, files in ((HERE,freeze['files_sha256']), (OWNER,freeze['source_files_sha256'])):
        for name, expected in files.items():
            if digest(base/name) != expected:
                raise ValueError(f'changed frozen input: {name}')
    protocol = load(HERE/'protocol.json')
    if (protocol['version'] != freeze['version'] or
            protocol['source_files_sha256'] != freeze['source_files_sha256']):
        raise ValueError('protocol identity mismatch')
    return protocol


def parent_modules():
    sys.path.insert(0,str(PARENT))
    try:
        return tuple(importlib.import_module(name) for name in ('record','solver','audit'))
    finally:
        sys.path.pop(0)


def linked(protocol, independent=False):
    record, _, audit = parent_modules()
    parent_protocol = load(PARENT/'protocol.json')
    if parent_protocol['literal_step_seconds'] != protocol['seconds_per_link']:
        raise ValueError('changed eligibility interval')
    accepted = load(PARENT/'results/study.json')
    if accepted['status'] != 'PASS':
        raise ValueError('unaccepted parent report')
    if independent:
        rows = audit.raw_rows()
        ledger = accepted['row_ledger']
        links = audit.links_from_raw(rows,parent_protocol,ledger,accepted['edge_ids'])
    else:
        rows = record.accepted_rows(parent_protocol)
        ledger, links = record.matrix(rows,protocol['seconds_per_link'])
        if record.encoded(ledger) != record.encoded(accepted['row_ledger']):
            raise ValueError('parent row eligibility disagreement')
    if ([b.source_row for _,b in links] != accepted['edge_ids'] or
            not all(a.label < b.label for a,b in zip(rows,rows[1:]))):
        raise ValueError('linked row or chronological identity disagreement')
    expected = protocol['cohort']
    if (len(rows),sum(not r.reasons for r in rows),len(links)) != (
        expected['rows'],expected['admitted_rows'],expected['links']
    ):
        raise ValueError('source denominators changed')
    return ledger, links


def chronological(links, limits):
    first,last = limits
    day = lambda pair: int(pair[1].label[8:10])
    return ([pair for pair in links if day(pair)<first],
            [pair for pair in links if first<=day(pair)<=last])
