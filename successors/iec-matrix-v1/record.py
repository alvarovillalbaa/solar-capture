"""Strict source-bound records; no external dataset or fitting package needed."""
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent;OWNER=HERE.parents[1];VERSION='en01/iec-matrix/1.0.0'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('duplicate JSON key')
            d[k]=v
        return d
    return json.loads(Path(p).read_bytes(),object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite JSON')))


def pack(x):
    if isinstance(x,Q):return str(x)
    if isinstance(x,dict):return {k:pack(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)):return [pack(v) for v in x]
    return x


def encoded(x):return (json.dumps(pack(x),sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()


def write(p,x):
    b=encoded(x)
    if len(b)>4194304:raise ValueError('4MiB record cap')
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(b)


def trees():
    d=load(HERE/'source-discovery.json');t=d['git_tree'];entries=t['tree'];assert not t['truncated'] and t['sha']==d['commit']['tree'];checks=[]
    for parent in ['', 'data','data/nrel_mpert','data/nrel_mpert/modules']:
        prefix=parent+'/' if parent else '';children=[]
        for e in entries:
            if e['path'].startswith(prefix):
                name=e['path'][len(prefix):]
                if name and '/' not in name:children.append((name,e))
        children.sort(key=lambda v:(v[0]+('/' if v[1]['type']=='tree' else '')).encode())
        body=b''.join(e['mode'].lstrip('0').encode()+b' '+name.encode()+b'\0'+bytes.fromhex(e['sha']) for name,e in children)
        digest=hashlib.sha1(b'tree '+str(len(body)).encode()+b'\0'+body).hexdigest()
        expected=t['sha'] if not parent else next(e['sha'] for e in entries if e['path']==parent)
        assert digest==expected;checks.append({'path':parent or '.','sha1':digest,'children':len(children)})
    return checks


def acquired():
    d=load(HERE/'acquisition.json');tree={e['path']:e for e in load(HERE/'source-discovery.json')['git_tree']['tree']}
    assert d['status']=='PASS' and len(d['rows'])==d['selected_blobs']==23 and d['selected_module_files']==20
    for r in d['rows']:
        p=HERE/r['local_path'];raw=p.read_bytes();git=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        assert not p.is_symlink() and p.parent==HERE/'raw' and sha(p)==r['sha256'] and len(raw)==r['bytes']==tree[r['source_path']]['size']
        assert git==r['git_blob_sha1']==tree[r['source_path']]['sha']
    trees();return d


def checked(pin):
    if sha(HERE/'freeze.json')!=pin:raise ValueError('external freeze')
    for base,mapping in [(HERE,load(HERE/'freeze.json')['files_sha256']),(OWNER,load(HERE/'source-binding.json')['owner_files'])]:
        for n,h in mapping.items():
            p=base/n
            if Path(n).is_absolute() or '..' in Path(n).parts or p.is_symlink() or not p.resolve().is_relative_to(base) or sha(p)!=h:raise ValueError('frozen source/path:'+n)
    acquired();return load(HERE/'protocol.json')
