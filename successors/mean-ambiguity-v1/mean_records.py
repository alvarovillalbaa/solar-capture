"""Bounded exclusive evidence and pinned immutable mean-POA sources."""
from fractions import Fraction as Q
import gzip
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent;OWNER=HERE.parents[1];PARENT=OWNER/'successors/poa-mean-bridge-v1';VERSION='en01/mean-ambiguity/1.0.0'
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def digest(raw):return hashlib.sha256(raw).hexdigest()
def sha(p):return digest(Path(p).read_bytes())
def decode(raw):
    def unique(items):
        out={}
        for k,v in items:
            if k in out:raise ValueError('duplicate JSON key')
            out[k]=v
        return out
    return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def load(p):return decode(Path(p).read_bytes())
def pack(v):
    if isinstance(v,Q):return str(v)
    if isinstance(v,dict):return {k:pack(x) for k,x in v.items()}
    if isinstance(v,(tuple,list)):return [pack(x) for x in v]
    return v
def encoded(v):return (json.dumps(pack(v),sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def write(p,v):
    raw=encoded(v);assert len(raw)<=4194304,'report cap';p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(raw)
def write_roots(path,raw):
    assert len(raw)<=16777216;buf=io.BytesIO()
    with gzip.GzipFile(fileobj=buf,mode='wb',filename='',mtime=0) as f:f.write(raw)
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(buf.getvalue())
def read_roots(path):
    with gzip.open(path,'rb') as f:raw=f.read(16777217)
    assert len(raw)<=16777216;return raw,decode(raw)
def checked(pin):
    assert sha(HERE/'freeze.json')==pin,'external freeze'
    for base,files in [(HERE,load(HERE/'freeze.json')['files_sha256']),(OWNER,load(HERE/'source-binding.json')['owner_files'])]:
        for n,h in files.items():
            p=base/n;assert not Path(n).is_absolute() and '..' not in Path(n).parts and not p.is_symlink() and p.resolve().is_relative_to(base) and sha(p)==h,n
    b=load(HERE/'source-binding.json')
    for n,k in [('freeze.json','parent_freeze_sha256'),('results/study.json','parent_study_sha256'),('results/audit.json','parent_audit_sha256')]:assert sha(PARENT/n)==b[k]
    return load(HERE/'protocol.json')
def manifests():
    study=load(PARENT/'results/study.json');audit=load(PARENT/'results/audit.json');assert study['status']==audit['status']=='PASS' and audit['study_sha256']==sha(PARENT/'results/study.json')
    acquisition=load(PARENT/'results/acquisition.json');horizontal=load(OWNER/'successors/pvgis-weather-intake-v1.0.2/results/acquisition.json');sites=load(PARENT/'requests.json')['sites'];assert len(acquisition['rows'])==len(horizontal['rows'])==len(sites)==3
    result=[]
    for new,old,site in zip(acquisition['rows'],horizontal['rows'],sites,strict=True):
        assert new['site_id']==old['site_id']==site['id'];path=PARENT/new['body']['path'];prior=OWNER/old['body']['path'];assert sha(path)==new['body']['sha256'] and sha(prior)==old['body']['sha256'];result.append((site,path,prior))
    return study,result
