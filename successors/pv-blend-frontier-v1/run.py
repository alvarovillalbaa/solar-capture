"""Capture or replay EN-01 blend training and retrospective frontiers."""

import argparse
from fractions import Fraction as Q
from itertools import chain
import json

from blend_source import HERE, inherited, need, partitions
from blend_audit import verify_blend
from frontier import cap_for_mean, choices, choose, efficient, maximum_curve, mean_curve, pooled, scores


def totals(pieces, sizes):
    mean = sum(p['MAE_K']*n for p,n in zip(pieces,sizes,strict=True))/sum(sizes)
    return {'MAE_K':mean,'maximum_K':max(p['maximum_K'] for p in pieces)}


def compute(protocol, pin):
    folds = []
    all_rows = []
    test_curves = []
    for limits,past,later in partitions(protocol):
        average,worst = mean_curve(past),maximum_curve(past)
        trained = choices(past,average,worst)
        mean_test,max_test = mean_curve(later),maximum_curve(later)
        test_curves.append((mean_test,max_test))
        weights = {'steady':Q(0),'memory':Q(1),**{k:s['weight'] for k,s in trained.items()}}
        folds.append({'days':limits,'links':[len(past),len(later)],
                      'training_frontier':efficient(average,worst),'trained_weights':trained,
                      'test_frontier':efficient(mean_test,max_test),
                      'test_scores':{name:scores(later,w) for name,w in weights.items()},
                      'retrospective':choices(later,mean_test,max_test)})
        all_rows.append(later)
    sizes = [len(r) for r in all_rows]
    combined = {name:totals([f['test_scores'][name] for f in folds],sizes) for name in folds[0]['test_scores']}
    joined = list(chain.from_iterable(all_rows))
    mean,worst = mean_curve(joined),maximum_curve(joined)
    shared = {'frontier':efficient(mean,worst),'guarded_choices':choices(joined,mean,worst)}
    independent = pooled([f['test_frontier'] for f in folds],sizes)
    steady = combined['steady']
    target = cap_for_mean(independent,steady['MAE_K'])
    separate = {}
    for name,cap in (('minimax_at_steady_mae',target),('mae_at_steady_worst',steady['maximum_K'])):
        weights = [choose(mean,worst,cap) for mean,worst in test_curves]
        measured = [scores(rows,w) for rows,w in zip(all_rows,weights,strict=True)]
        separate[name] = {**totals(measured,sizes),'weights':weights}
    need(sum(sizes)==protocol['cohort']['test_links'],'held-out denominator')
    return {'status':'PASS','version':protocol['version'],'freeze_sha256':pin,'counts':protocol['cohort'],
            'folds':folds,'pooled':{'scores':combined,'shared_retrospective':shared,
                                  'separate_retrospective':{'frontier':independent,'guarded_choices':separate}},
            'weather_alignment':'beginning_only','independent_site_validation':False,'new_measurements':0}


def artifact(path, data, capture):
    encoded = (json.dumps(data,sort_keys=True,separators=(',',':'),default=str,allow_nan=False)+'\n').encode()
    if capture:
        with path.open('xb') as stream:
            stream.write(encoded)
    else:
        need(path.read_bytes()==encoded,f'exact replay of {path.name}')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('capture','replay'))
    cli.add_argument('--freeze-sha256',required=True)
    args = cli.parse_args()
    path = HERE/'freeze.json'
    need(inherited.digest(path)==args.freeze_sha256,'externally pinned freeze')
    freeze = inherited.load(path)
    for n,digest in freeze['files_sha256'].items():
        need(inherited.digest(HERE/n)==digest,f'frozen implementation {n}')
    protocol = inherited.load(HERE/'protocol.json')
    need(freeze['before_first_complete_matrix'] and freeze['version']==protocol['version'] and
         freeze['source_files_sha256']==protocol['source_files_sha256'],'frozen design')
    capture = args.mode=='capture'
    results = HERE/'results'
    if capture:
        results.mkdir()
        artifact(results/'first-attempt.json',{'freeze_sha256':args.freeze_sha256,'exclusive':True},True)
    study = compute(protocol,args.freeze_sha256)
    artifact(results/'study.json',study,capture)
    artifact(results/'audit.json',verify_blend(protocol,study),capture)
    print(json.dumps({'status':'PASS','counts':study['counts'],'scientific_sha256':
                      {n:inherited.digest(results/f'{n}.json') for n in ('study','audit')}},sort_keys=True))


if __name__=='__main__':
    main()
