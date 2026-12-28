"""Capture or replay the fixed-calibration PV forcing comparison."""

import argparse
from collections import defaultdict
from fractions import Fraction as Q
import json

from timing_audit import audit
from timing_metrics import decomposition, measures
from timing_source import HERE, forecast, inherited, need, partitions, score_inputs, source


def rerun(training,test,side,card,protocol):
    data,_,_ = inherited.parent_modules()
    samples = list(data.samples(training,side))
    memory,budget = (Q(card[k]) for k in ('coefficient','training_error_K'))
    scale = protocol['forecast_ticks_per_K']
    fit = {'coefficient':memory,'training_error_K':budget,'cap_scaled_rise_K':Q(card['cap_scaled_rise_K']),
           'forces':{}}
    for j,forcing_side in enumerate(('left','right')):
        queries = [(p[j].G,-p[j].wind) for p in test]
        cap,outside,drive = forecast.extend(samples,queries,memory,budget)
        needs = cap==fit['cap_scaled_rise_K']
        predictions = forecast.predict(test,forcing_side,memory,drive,scale)
        if side==forcing_side:
            needs = needs and outside==card['queries_without_training_successor'] and predictions==card['forecasts']
        need(needs,'unchanged fitted response and matched forecasts')
        fit['forces'][forcing_side] = {'queries_without_training_successor':outside,'forecasts':predictions}
    row_pair = [fit['forces'][s]['forecasts'] for s in ('left','right')]
    return fit,score_inputs(test,*row_pair,scale)


def calculate(p,pin):
    protocol,prior,links = source(p)
    merged = defaultdict(list)
    folds = []
    test_ids = set()
    for limits,old,training,test in partitions(p,prior,links):
        fits,measured = {},{}
        for side in p['forcing_sides']:
            for arm in p['arms']:
                key = f'{side}_{arm}'
                fits[key],rows = rerun(training,test,side,old['arms'][key],protocol)
                measured[key] = measures(rows)
                merged[key].extend(rows)
        need(not(test_ids & set(old['test_edge_ids'])),'unique evaluation links')
        test_ids.update(old['test_edge_ids'])
        folds.append({'days':limits,'training_link_count':len(training),'test_link_count':len(test),
                      'test_segment_count':old['test_segments'],'fits':fits,'scores':measured,
                      'contrasts':decomposition(measured,p['arms'])})
    pooled = {key:measures(rows) for key,rows in merged.items()}
    need(len(test_ids)==p['cohort']['test_links'] and
         sum(f['test_segment_count'] for f in folds)==p['cohort']['test_segments'],'complete crossed cohort')
    counts = {**prior['counts'],'forecast_series':sum(2*len(f['fits']) for f in folds),
              'forecast_points':2*sum(map(len,merged.values())),
              'continuous_minima':2*(len(pooled)+sum(len(f['fits']) for f in folds))}
    return {'status':'PASS','version':p['version'],'freeze_sha256':pin,'counts':counts,'folds':folds,
            'pooled':{'scores':pooled,'contrasts':decomposition(pooled,p['arms'])},
            'new_measurements':0,'physical_clock_identified':False,'electrical_yield_validated':False}


def save(path,value,capture):
    raw = (json.dumps(value,sort_keys=True,separators=(',',':'),default=str)+'\n').encode()
    need(len(raw)<4*1024**2,'bounded result artifact')
    if capture:
        with path.open('xb') as stream:
            stream.write(raw)
    else:
        need(path.read_bytes()==raw,f'exact replay {path.name}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('capture','replay'))
    parser.add_argument('--freeze-sha256',required=True)
    args = parser.parse_args()
    frozen = HERE/'freeze.json'
    pin = args.freeze_sha256
    need(inherited.digest(frozen)==pin,'externally pinned freeze')
    freeze,p = [inherited.load(HERE/f'{name}.json') for name in ('freeze','protocol')]
    need(freeze['before_first_calculation'] and freeze['version']==p['version'],'same registered design')
    for name,digest in freeze['files_sha256'].items():
        need(inherited.digest(HERE/name)==digest,f'changed frozen source {name}')
    first = args.mode=='capture'
    out = HERE/'results'
    if first:
        out.mkdir()
        save(out/'first-attempt.json',{'freeze_sha256':pin,'exclusive':True},first)
    result = calculate(p,pin)
    save(out/'study.json',result,first)
    save(out/'audit.json',audit(p,result),first)
    print(json.dumps({'status':'PASS','counts':result['counts'],'scientific_sha256':
                      {name:inherited.digest(out/f'{name}.json') for name in ('study','audit')}},sort_keys=True))


if __name__=='__main__':
    main()
