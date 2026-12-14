"""Shared evidence I/O and immutable upstream manifests; no thermal solver."""
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
MEAN = OWNER/'successors/mean-ambiguity-v1'
VERSION = 'en01/thermal-chronology/1.0.0'


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


shared = module('_chronology_shared_io', MEAN/'mean_records.py')
load, encoded, sha, digest = shared.load, shared.encoded, shared.sha, shared.digest
PARENT = shared.PARENT


def write(path, value):
    raw = encoded(value)
    assert len(raw) <= 8388608, 'bounded report'
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)


def checked(pin):
    assert sha(HERE/'freeze.json') == pin, 'external freeze'
    for base, names in [(HERE, load(HERE/'freeze.json')['files_sha256']),
                        (OWNER, load(HERE/'source-binding.json')['owner_files'])]:
        for name, wanted in names.items():
            path = base/name
            assert not Path(name).is_absolute() and '..' not in Path(name).parts
            assert not path.is_symlink() and path.resolve().is_relative_to(base) and sha(path) == wanted, name
    shared.checked('782f697e0711bcc3e30d8ecea9e0505219b2e404fabb4cfb0e648e6853669281')
    return load(HERE/'protocol.json')


def upstream():
    parent, manifests = shared.manifests()
    report = load(MEAN/'results/study.json')
    audit = load(MEAN/'results/audit.json')
    raw, roots = shared.read_roots(MEAN/'results/roots.json.gz')
    assert report['status'] == audit['status'] == 'PASS'
    assert audit['study_sha256'] == sha(MEAN/'results/study.json')
    assert digest(raw) == report['root_payload_sha256'] and len(roots) == 78840
    return parent, manifests, roots
