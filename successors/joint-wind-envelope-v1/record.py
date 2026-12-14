"""Strict I/O and source manifests; no thermal or extremal model."""
from decimal import Decimal
import gzip
import hashlib
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = OWNER / 'successors/poa-mean-bridge-v1'
VERSION = 'en01/joint-wind-envelope/1.0.0'
PARENT_SHA = 'e67b47576a8c0c3b7e8c415f96c19c369ad491944df779bba61066a37f2ec100'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def encoded(obj):
    return (json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def decode(raw, decimal=False):
    def unique(items):
        out = {}
        for k, v in items:
            if k in out:
                raise ValueError('duplicate JSON key')
            out[k] = v
        return out
    options = {'object_pairs_hook': unique, 'parse_constant': lambda x: (_ for _ in ()).throw(ValueError(x))}
    if decimal:
        options['parse_float'] = Decimal
    return json.loads(raw, **options)


def load(path):
    return decode(path.read_bytes())


def exclusive(path, obj):
    raw = encoded(obj)
    if len(raw) > 4194304:
        raise ValueError('4MiB report cap')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)


def confined(base, name):
    path = base / name
    if Path(name).is_absolute() or '..' in Path(name).parts or path.is_symlink() or not path.resolve().is_relative_to(base):
        raise ValueError('source path escapes')
    return path


def checked(pin):
    if sha(HERE / 'freeze.json') != pin:
        raise ValueError('external freeze differs')
    for base, mapping in [(HERE, load(HERE / 'freeze.json')['files_sha256']), (OWNER, load(HERE / 'source-binding.json')['owner_files'])]:
        for name, digest in mapping.items():
            if sha(confined(base, name)) != digest:
                raise ValueError('immutable input differs:' + name)
    return load(HERE / 'protocol.json')


def manifests():
    if sha(PARENT / 'results/study.json') != PARENT_SHA or sha(PARENT / 'results/audit.json') != 'ba83b281dd66af76955b9a9bdcaa0020640671ee3d46c35c18356daab6272c2c':
        raise ValueError('accepted parent differs')
    sites = load(PARENT / 'requests.json')['sites']
    acquired = load(PARENT / 'results/acquisition.json')['rows']
    horizontal = load(OWNER / 'successors/pvgis-weather-intake-v1.0.2/results/acquisition.json')['rows']
    result = []
    for site, poa, prior in zip(sites, acquired, horizontal, strict=True):
        if not site['id'] == poa['site_id'] == prior['site_id']:
            raise ValueError('source site link differs')
        path = confined(PARENT, poa['body']['path'])
        old = confined(OWNER, prior['body']['path'])
        if sha(path) != poa['body']['sha256'] or sha(old) != prior['body']['sha256'] or path.stat().st_size != poa['body']['bytes'] or old.stat().st_size != prior['body']['bytes']:
            raise ValueError('source raw identity differs')
        result.append((site, path, old))
    if len(result) != 3:
        raise ValueError('three complete sites required')
    return result


def table(raw, mode):
    if len(raw) > 16777216:
        raise ValueError('16MiB uncompressed table cap')
    path = HERE / 'results/hours.csv.gz'
    if mode == 'capture':
        packed = gzip.compress(raw, compresslevel=9, mtime=0)
        if len(packed) > 4194304:
            raise ValueError('4MiB compressed table cap')
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(packed)
    else:
        with gzip.open(path, 'rb') as stream:
            if stream.read(16777217) != raw:
                raise ValueError('full hourly table replay differs')
    return {'path': 'results/hours.csv.gz', 'canonical_sha256': hashlib.sha256(raw).hexdigest(), 'canonical_bytes': len(raw), 'gzip_sha256': sha(path), 'gzip_bytes': path.stat().st_size}


def read_table(binding):
    path = confined(HERE, binding['path'])
    if sha(path) != binding['gzip_sha256'] or path.stat().st_size != binding['gzip_bytes']:
        raise ValueError('hour table container differs')
    with gzip.open(path, 'rb') as stream:
        raw = stream.read(16777217)
    if len(raw) != binding['canonical_bytes'] or len(raw) > 16777216 or hashlib.sha256(raw).hexdigest() != binding['canonical_sha256']:
        raise ValueError('hour table canonical identity differs')
    return raw
