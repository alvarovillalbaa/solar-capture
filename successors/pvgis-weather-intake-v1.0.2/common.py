"""Successor bindings;the first intake and both raw responses stay immutable."""
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent; OWNER = HERE.parents[1]; CORE = HERE.parent/'pvgis-weather-intake-v1'
sys.path.insert(0, str(CORE)); import records
VERSION = 'en01/pvgis-weather-intake/1.0.2'
CORE_FREEZE = 'e5e7d6540e9fde6869bf650b04d2fd569bfbb30020bfb65b92194efd209a9e9a'
sha, load, encoded, write = records.sha, records.load, records.encoded, records.write


def checked(pin):
    if sha(HERE/'freeze.json') != pin:
        raise ValueError('external successor freeze')
    records.checked(CORE_FREEZE)
    freeze = load(HERE/'freeze.json')
    for base, files in ((HERE, freeze['files_sha256']), (OWNER, freeze['parent_files_sha256'])):
        for name, digest in files.items():
            path = base/name
            if Path(name).is_absolute() or '..' in Path(name).parts or path.is_symlink() or not path.resolve().is_relative_to(base) or sha(path) != digest:
                raise ValueError('successor/parent source binding: '+name)
    return load(HERE/'protocol.json')
