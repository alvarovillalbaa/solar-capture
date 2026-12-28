"""Strict,exclusive source and model-certificate records."""
from decimal import Decimal
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent; OWNER = HERE.parents[1]
VERSION = 'en01/poa-mean-bridge/1.0.0'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def loads(raw, decimal=False):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('duplicate JSON key: '+key)
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs, parse_float=Decimal if decimal else float,
                      parse_constant=lambda v: (_ for _ in ()).throw(ValueError('nonfinite JSON: '+v)))


def load(path, decimal=False):
    return loads(Path(path).read_bytes(), decimal)


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def write(path, value):
    raw = encoded(value)
    if len(raw) > 4194304:
        raise ValueError('4MiB report cap')
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)


def checked(pin):
    if sha(HERE/'freeze.json') != pin:
        raise ValueError('external freeze mismatch')
    for base, files in ((HERE, load(HERE/'freeze.json')['files_sha256']), (OWNER, load(HERE/'source-binding.json')['owner_files'])):
        for name, digest in files.items():
            path = base/name
            if Path(name).is_absolute() or '..' in Path(name).parts or path.is_symlink() or not path.resolve().is_relative_to(base) or sha(path) != digest:
                raise ValueError('bound source changed/unconfined: '+name)
    return load(HERE/'protocol.json')
