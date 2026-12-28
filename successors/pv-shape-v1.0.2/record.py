"""Pin accepted July evidence and describe the seven ordered fit families."""
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
FAIMAN = OWNER/'successors/constant-faiman-v1'
RAW = OWNER/'successors/measured-module-intake-v1/raw/2018_07.csv'
VERSION = 'en01/pv-shape/1.0.2'
PINS = {'successors/constant-faiman-v1/freeze.json':'19966d4a23e7cc06a103206d32945632a53e0762e798966bb9b05fb45bbeeaa3',
    'successors/constant-faiman-v1/protocol.json':'c458eff4ec665544e312b2b31c3b6852129d358b77e6ecfd302076e711ddf4e8',
    'successors/constant-faiman-v1/results/study.json':'53d4ea0198fe6af0ad0eab6cfbcca756ff2af93752a8bdd0c0991429620c9446',
    'successors/constant-faiman-v1/results/rows.csv':'ca106d9fa77824d696464f7004b4010bba15b516e24f6e45c2f7de2beaee8676',
    'successors/constant-faiman-v1/audit-v1.0.1/freeze.json':'f6f1ad5175e2a4e1c5bcaf46ce20617c5e466ffdfde3100ef4165eb2b4608cca',
    'successors/constant-faiman-v1/audit-v1.0.1/results/audit.json':'1f1bd0413155d0ae9debf6e107c818809cc1b3300b15a618e2f5f4238136d79e',
    'successors/measured-module-intake-v1/raw/2018_07.csv':'40d84aaea31995b619dcd86fdd2a42d5ae0c35e75b53fe4bad3cd5369f858a4b'}
spec = importlib.util.spec_from_file_location('_pv_shape_source_io',FAIMAN/'record.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
load, encoded, write = prior.load, prior.encoded, prior.write


class Row(NamedTuple):
    source_row: int
    label: str
    G: Q | None
    wind: Q | None
    air: Q | None
    backside: Q | None
    reasons: tuple[str,...]

    @property
    def rise(self):
        return self.backside-self.air


class Family(NamedTuple):
    name: str
    proportional: bool
    group: tuple[int,...]
    axes: tuple[int,...]


# Coordinates increase with irradiance and decrease with recorded wind.
FAMILIES = (
    Family('constant_coefficient',True,(),()),
    Family('arbitrary_wind_coefficient',True,(1,),()),
    Family('monotone_wind_coefficient',True,(),(1,)),
    Family('arbitrary_static_rise',False,(0,1),()),
    Family('irradiance_order_rise',False,(1,),(0,)),
    Family('wind_order_rise',False,(0,),(1,)),
    Family('joint_order_rise',False,(),(0,1)),
)


def need(condition,message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def verify_files(base,mapping):
    for name,digest in mapping.items():
        p=base/name
        need(not Path(name).is_absolute() and '..' not in Path(name).parts and not p.is_symlink() and p.resolve().is_relative_to(base), 'confined path')
        need(sha(p)==digest,'source file differs: '+name)


def checked(pin):
    freeze=HERE/'freeze.json'
    need(sha(freeze)==pin,'external science freeze identity')
    registry=load(freeze)
    need(registry['version']==VERSION and registry['before_first_complete_matrix'] is True,'frozen version')
    verify_files(HERE,registry['files_sha256'])
    verify_files(OWNER,load(HERE/'source-binding.json')['owner_files'])
    protocol=load(HERE/'protocol.json')
    need(protocol['version']==VERSION and protocol['families']==[f.name for f in FAMILIES],'protocol family registry')
    return protocol


def parent():
    verify_files(OWNER,PINS)
    s=load(FAIMAN/'results/study.json')
    audit=load(FAIMAN/'audit-v1.0.1/results/audit.json')
    need(s['status']=='COMPLETE_CONDITIONAL_MODEL_CLASS_PROOF' and audit['status']=='PASS' and audit['study_sha256']==PINS['successors/constant-faiman-v1/results/study.json'],'accepted corrected audit')
    need(s['CSV_sha256']=={'rows.csv':PINS['successors/constant-faiman-v1/results/rows.csv']},'accepted row artifact')
    return s


def header(pin,protocol):
    return {'version':VERSION,'status':'PASS','freeze_sha256':pin,'parent_pins':PINS,
        'cohort':protocol['cohort'],'units':protocol['units'],'limits':protocol['limits'],
        'new_measurements':0,'physical_validation':False,'independent_holdout':False,
        'source_clock_adjusted':False,'source_rows_removed_as_outliers':0,
        'energy_computed':False,'native_or_consumer_admission':False,'operating_authority':'none'}
