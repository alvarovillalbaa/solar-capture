"""Strict byte-pinned records,exclusive writes and source-reader admission."""
from fractions import Fraction as Q
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = OWNER/'successors/measured-module-intake-v1'
VERSION = 'en01/constant-faiman/1.0.0'
PINS = {'freeze.json': '8ab813aae77b19d4331ccbd90958b9b23a8b365192a301127f607c1db407e91a',
        'results/study.json': '055b7a17ec652c4e94de9152a03db67cd00a02ef88c40236987fa29682907e25',
        'results/audit.json': '579091990e4c63d3c8367a34d90996b8e077becb788dae0d05ad718027abedaa',
        'raw/2018_07.csv': '40d84aaea31995b619dcd86fdd2a42d5ae0c35e75b53fe4bad3cd5369f858a4b'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    def unique(items):
        out = {}
        for k, v in items:
            if k in out:
                raise ValueError('duplicate key')
            out[k] = v
        return out
    return json.loads(Path(path).read_bytes(), object_pairs_hook=unique,
                      parse_constant=lambda v: (_ for _ in ()).throw(ValueError(v)))


def pack(obj):
    if isinstance(obj, Q):
        return str(obj)
    if isinstance(obj, dict):
        return {k: pack(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [pack(v) for v in obj]
    return obj


def encoded(obj):
    return (json.dumps(pack(obj), sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def write(path, obj):
    raw = encoded(obj)
    if len(raw) > 2097152:
        raise ValueError('2MiB record cap')
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)


def checked(pin):
    if sha(HERE/'freeze.json') != pin:
        raise ValueError('external freeze pin')
    for base, mapping in [(HERE, load(HERE/'freeze.json')['files_sha256']),
                          (OWNER, load(HERE/'source-binding.json')['owner_files'])]:
        for name, digest in mapping.items():
            file = base/name
            if Path(name).is_absolute() or '..' in Path(name).parts or file.is_symlink() or not file.resolve().is_relative_to(base) or sha(file) != digest:
                raise ValueError('changed/unconfined source:'+name)
    assert all(sha(PARENT/n) == h for n, h in PINS.items())
    protocol = load(HERE/'protocol.json')
    assert protocol['version'] == VERSION and protocol['rows'] == 3372
    return protocol


def source_rows():
    spec = importlib.util.spec_from_file_location('_pv_classfit_source', PARENT/'source.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    rows, intake = module.read_csv()
    old = load(PARENT/'results/study.json')
    assert intake == old['intake']
    selected = []
    for row in rows:
        v = row['values']
        reasons = ['missing:'+n for n in ['Tbom', 'AIR_TEMP', 'Gpoa', 'WIND_SPEED'] if v[n] is None]
        if v['Gpoa'] is not None and v['Gpoa'] < 0:
            reasons.append('negative:irradiance')
        if v['WIND_SPEED'] is not None and v['WIND_SPEED'] < 0:
            reasons.append('negative:wind')
        selected.append({'source_row': row['source_row'], 'label': row['label'], 'reasons': reasons,
                         'G': v['Gpoa'], 'wind': v['WIND_SPEED'], 'air': v['AIR_TEMP'], 'observed': v['Tbom'],
                         'rise': v['Tbom']-v['AIR_TEMP'] if v['Tbom'] is not None and v['AIR_TEMP'] is not None else None})
    assert len(selected) == 3372 and sum(not r['reasons'] for r in selected) == 3146
    return selected, intake
