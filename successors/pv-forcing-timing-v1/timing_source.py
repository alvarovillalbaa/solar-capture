"""Reopen the accepted forecasts, method and measurement roles."""

from datetime import date
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
BLEND = HERE.parent/'pv-blend-frontier-v1'
sys.path.insert(0,str(BLEND))
from blend_source import admit, forecast, inherited, need, score_inputs, verify
from frontier import maximum_curve, mean_curve, minimum, scores
sys.path.pop(0)


def source(p,*,independent=False):
    protocol,study,links = admit(p,independent=independent)
    receipt = inherited.load(OWNER/'docs/results/2026/11-24/pv-memory-transfer-verification.json')
    pins = p['source_files_sha256']
    need(receipt['status']=='PASS' and receipt['counts']==study['counts'] and
         receipt['freeze_sha256']==study['freeze_sha256'],'same accepted chronological forecasts')
    for name in ('study','audit'):
        need(receipt['scientific_sha256'][name]==pins[f'successors/pv-memory-transfer-v1/results/{name}.json'],
             'same accepted forecast result hash')
    recorded_blend = inherited.load(BLEND/'freeze.json')
    for name,digest in recorded_blend['files_sha256'].items():
        need(inherited.digest(BLEND/name)==digest,f'unchanged method {name}')
    need(p['forcing_sides']==protocol['forcing_modes']==['left','right'] and p['arms']==['steady','memory'],
         'complete two-by-two design')
    return protocol,study,links


def partitions(p,parent,links,*,independent=False):
    for limits,fold in zip(p['folds'],parent['folds'],strict=True):
        if independent:
            first,last = [date(2018,7,n) for n in limits]
            training,test = [],[]
            for pair in links:
                when = date.fromisoformat(pair[1].label.split('T')[0])
                if when<first:
                    training.append(pair)
                elif when<=last:
                    test.append(pair)
        else:
            training,test = inherited.chronological(links,limits)
        prior_ids,new_ids = ([r.source_row for _,r in subset] for subset in (training,test))
        need(prior_ids==fold['training_edge_ids'] and new_ids==fold['test_edge_ids'] and
             max(prior_ids)<min(new_ids),'strict original training and evaluation split')
        yield limits,fold,training,test
