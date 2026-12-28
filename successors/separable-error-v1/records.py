"""Pinned parent sources; isolate the two immutable parser modules."""
from functools import lru_cache
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = OWNER / 'successors/iec-matrix-v1'
VERSION = 'en01/separable-error/1.0.0'


@lru_cache(maxsize=1)
def legacy():
    def module(name, path):
        spec = importlib.util.spec_from_file_location(name, path)
        obj = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(obj)
        return obj
    io = module('_separable_parent_record', PARENT / 'record.py')
    previous = sys.modules.get('record')
    sys.modules['record'] = io
    try:
        primary = module('_separable_parent_model', PARENT / 'model.py')
        independent = module('_separable_parent_audit', PARENT / 'audit.py')
    finally:
        if previous is None:
            del sys.modules['record']
        else:
            sys.modules['record'] = previous
    return io, primary, independent


sha = legacy()[0].sha
load = legacy()[0].load
pack = legacy()[0].pack
encoded = legacy()[0].encoded
write = legacy()[0].write


def checked(pin):
    if sha(HERE / 'freeze.json') != pin:
        raise ValueError('external freeze')
    for base, mapping in [(HERE, load(HERE / 'freeze.json')['files_sha256']), (OWNER, load(HERE / 'source-binding.json')['owner_files'])]:
        for name, value in mapping.items():
            p = base / name
            if Path(name).is_absolute() or '..' in Path(name).parts or p.is_symlink() or not p.resolve().is_relative_to(base) or sha(p) != value:
                raise ValueError('frozen source/path:' + name)
    legacy()[0].acquired()
    parent = load(PARENT / 'results/study.json')
    audit = load(PARENT / 'results/audit.json')
    assert parent['status'] == audit['status'] == 'PASS' and audit['study_sha256'] == sha(PARENT / 'results/study.json')
    return load(HERE / 'protocol.json')


def source(independent=False):
    _, primary, other = legacy()
    result = []
    for spec in load(PARENT / 'inputs.json')['modules']:
        path = PARENT / spec['local_path']
        rows = other.parse(path, spec['module']) if independent else primary.parse(path.read_bytes(), spec['module'])
        text = path.read_text(encoding='utf-8-sig')
        technology = [line.removeprefix('  Technology: ') for line in text.splitlines() if line.startswith('  Technology: ')]
        assert len(technology) == 1
        note = 'Uncertainty for crystalline silicon modules: Pm = ± 2.8%' in text
        assert note
        result.append({'module': spec['module'], 'source_path': spec['local_path'], 'source_sha256': sha(path),
                       'source_technology': technology[0], 'crystalline_footnote_present': note,
                       'rows': [{'source_row': r['source_row'], 'G': r['irradiance_W_m2'], 'T': r['temperature_C'], 'P': r['p_mp_W']} for r in rows]})
    return result
