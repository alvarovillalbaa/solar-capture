"""Capture or replay EN-01 chronological thermal forecasts and their exact audit."""

import argparse
from fractions import Fraction as Q
import json

from forecast import predict, result_for
from scoring import summaries
from source import HERE, checked, chronological, digest, linked
from verify import run as independent


def study(protocol, freeze):
    ledger,links = linked(protocol)
    scale = protocol['forecast_ticks_per_K']
    folds = []
    comparisons = []
    for limits in protocol['test_day_ranges_inclusive']:
        training,test = chronological(links,limits)
        arms = {f'{side}_{arm}':result_for(training,test,side,arm,protocol)
                for side in protocol['forcing_modes'] for arm in ('steady','memory')}
        persistence = predict(test,'left',Q(1),[(Q(0),Q(0))]*len(test),scale)
        predictions = {'persistence':persistence, **{name:r['forecasts'] for name,r in arms.items()}}
        regimes = [(test,predictions)]
        left_ids = {a.source_row for a,_ in test}
        right_ids = [b.source_row for _,b in test]
        folds.append({'test_days':limits, 'training_edge_ids':[b.source_row for _,b in training],
                      'test_edge_ids':right_ids, 'test_segments':len(left_ids-set(right_ids)),
                      'arms':arms, 'persistence':persistence, 'summary':summaries(regimes,scale)})
        comparisons.extend(regimes)
    counts = {'literal_rows':len(ledger),'refused_rows':sum(bool(r['source_reasons']) for r in ledger),
              'source_links':len(links),'test_links':sum(len(test) for test,_ in comparisons),
              'test_segments':sum(f['test_segments'] for f in folds),'folds':len(folds)}
    if counts['test_links']!=protocol['cohort']['test_links']:
        raise ValueError('test denominators changed')
    # JSON normalization also makes identical row metadata available to the independent audit.
    ledger = json.loads(json.dumps(ledger))
    return {'status':'PASS','version':protocol['version'],'freeze_sha256':freeze,'counts':counts,
            'row_ledger':ledger,'admitted_edge_ids':[r.source_row for _,r in links],'folds':folds,
            'summary':summaries(comparisons,scale),'forecast_ticks_per_K':scale,
            'source_files_sha256':protocol['source_files_sha256'],
            'exposed_module_month':True,'independent_site_validation':False,'new_measurements':0}


def artifact(path, data, capture):
    raw = (json.dumps(data,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
    if capture:
        with path.open('xb') as stream:
            stream.write(raw)
    elif path.read_bytes()!=raw:
        raise ValueError(f'different replay outcome: {path.name}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('capture','replay'))
    parser.add_argument('--freeze-sha256',required=True)
    args = parser.parse_args()
    protocol = checked(args.freeze_sha256)
    capture = args.mode=='capture'
    out = HERE/'results'
    if capture:
        out.mkdir()
        artifact(out/'first-attempt.json',{'freeze_sha256':args.freeze_sha256,'preserve_on_failure':True},True)
    model = study(protocol,args.freeze_sha256)
    artifact(out/'study.json',model,capture)
    check = independent(protocol,model)
    artifact(out/'audit.json',check,capture)
    print(json.dumps({'status':'PASS','counts':model['counts'],'scientific_sha256':
                      {n:digest(out/f'{n}.json') for n in ('study','audit')}},sort_keys=True))


if __name__=='__main__':
    main()
