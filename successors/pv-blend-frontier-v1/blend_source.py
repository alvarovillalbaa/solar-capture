"""Admit the frozen chronological forecasts and build past-only blend inputs."""

from fractions import Fraction as Q
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
TRANSFER = HERE.parent/'pv-memory-transfer-v1'
sys.path.insert(0,str(TRANSFER))
import forecast
import source as inherited
import verify
sys.path.remove(str(TRANSFER))


def need(condition, message):
    if not condition:
        raise ValueError(message)


def admit(protocol, independent=False):
    for name,pin in protocol['source_files_sha256'].items():
        need(inherited.digest(OWNER/name)==pin,f'frozen source {name}')
    pin = protocol['source_files_sha256']['successors/pv-memory-transfer-v1/freeze.json']
    previous = inherited.checked(pin)
    study,audit = (inherited.load(TRANSFER/'results'/f'{role}.json') for role in ('study','audit'))
    need(study['status']==audit['status']=='PASS' and study['freeze_sha256']==audit['freeze_sha256']==pin and
         study['counts']==audit['counts']==protocol['cohort'] and
         previous['test_day_ranges_inclusive']==protocol['folds'],'same accepted chronological roles')
    ledger,links = inherited.linked(previous, independent=independent)
    need(study['row_ledger']==json.loads(json.dumps(ledger)) and
         study['admitted_edge_ids']==[b.source_row for _,b in links],
         'same observations, refusals and eligible links')
    return previous, study, links


def score_inputs(links, steady, memory, scale):
    result = []
    for (_,right),base,transient in zip(links,steady,memory,strict=True):
        need(right.source_row==base[0]==transient[0],'matched prediction row')
        a,b = (Q(sum(p[1:]),4*scale)-right.backside for p in (base,transient))
        result.append((a,b-a))
    return result


def past_predictions(training, card, scale):
    data,_,_ = inherited.parent_modules()
    memory,error = (Q(card[k]) for k in ('coefficient','training_error_K'))
    samples = list(data.samples(training,'left'))
    _,_,drive = forecast.extend(samples,[s.point for s in samples],memory,error)
    return forecast.predict(training,'left',memory,drive,scale)


def partitions(protocol):
    previous,study,links = admit(protocol)
    scale = previous['forecast_ticks_per_K']
    for limits,fold in zip(protocol['folds'],study['folds'],strict=True):
        training,test = inherited.chronological(links,limits)
        need([r.source_row for _,r in training]==fold['training_edge_ids'] and
             [r.source_row for _,r in test]==fold['test_edge_ids'],'strict source chronology')
        cards = [fold['arms'][f'left_{arm}'] for arm in ('steady','memory')]
        past = score_inputs(training,*(past_predictions(training,c,scale) for c in cards),scale)
        later = score_inputs(test,*(c['forecasts'] for c in cards),scale)
        yield limits,past,later
