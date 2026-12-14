"""Check every crossed prediction and certify continuous weight minima."""

from collections import defaultdict
from fractions import Fraction as Q

from timing_metrics import METRICS, PROBES
from timing_source import need, partitions, source, verify


def directed_ticks(test,forcing,band,memory,scale):
    last_id = None
    forecasts = []
    for (left,right),row,(lo,hi) in zip(test,forcing,band,strict=True):
        if last_id!=left.source_row:
            left_tick,right_tick = divmod(left.backside.numerator*scale,left.backside.denominator)
            state = [left_tick,left_tick+bool(right_tick)]*2
        updated = []
        for i,(prior,x) in enumerate(zip(state,(lo,lo,hi,hi),strict=True)):
            exact = prior*memory+scale*((1-memory)*row.air+x)
            q,r = divmod(exact.numerator,exact.denominator)
            updated.append(q+bool(i%2 and r))
        state = updated
        last_id = right.source_row
        forecasts.append([last_id,*state])
    return forecasts


def check_fit(training,test,fit,card,side,arm,protocol,nsegments):
    rho,budget,_ = verify.fit_certificate(training,side,arm,card,protocol)
    need(fit['coefficient']==rho and fit['training_error_K']==budget,'unchanged calibration')
    samples = [verify.costs(v,side,rho) for v in training]
    ticks = protocol['forecast_ticks_per_K']
    for j,label in enumerate(('left','right')):
        forcing = [pair[j] for pair in test]
        cap,outside,band = verify.scan_band(samples,[(v.G,-v.wind) for v in forcing],budget)
        selected = fit['forces'][label]
        need(cap==fit['cap_scaled_rise_K']==Q(card['cap_scaled_rise_K']) and
             outside==selected['queries_without_training_successor'],'independent cap and extrapolation')
        forecasts = selected['forecasts']
        need(forecasts==directed_ticks(test,forcing,band,rho,ticks),'independent directed prediction ticks')
        if label==side:
            need(forecasts==card['forecasts'],'exact previous matched predictions')
        resets = verify.trajectory(test,label,rho,band,forecasts,ticks)
        need(resets==nsegments,'same observed starts and unrounded trajectory enclosure')
    a,b = (fit['forces'][s]['forecasts'] for s in ('left','right'))
    return [(Q(sum(x[1:]),4*ticks)-right.backside,Q(sum(y[1:])-sum(x[1:]),4*ticks))
            for (_,right),x,y in zip(test,a,b,strict=True)]


def check_score(rows,report):
    weight = report['weight']
    signed = [a+b*weight for a,b in rows]
    signed_abs = [abs(z) for z in signed]
    need(0<=weight<=1 and report['MAE_K']==sum(signed_abs)/len(rows) and
         report['maximum_K']==max(signed_abs),'score reproduced from every measured link')
    return signed


def check_metrics(rows,report):
    for key,w in PROBES.items():
        need(report[key]['weight']==w,'same registered weather weights')
        check_score(rows,report[key])
    for key in METRICS:
        entry = report[f'minimum_{key}']
        w = entry['weight']
        signed = check_score(rows,entry)
        if key=='MAE_K':
            slopes = [b if e>0 else -b if e<0 else Q(0) for e,(_,b) in zip(signed,rows,strict=True)]
            at_zero = sum(abs(b) for e,(_,b) in zip(signed,rows,strict=True) if not e)
            dl,dr = sum(slopes)-at_zero,sum(slopes)+at_zero
        else:
            top = entry['maximum_K']
            supports = [s*b for e,(_,b) in zip(signed,rows,strict=True) for s in (-1,1) if s*e==top]
            dl,dr = min(supports),max(supports)
        need((w==0 or dl<0) and (w==1 or dr>=0),'one-sided slopes certify earliest minimum on the full interval')


def check_decomposition(values,report,arms):
    for arm in arms:
        u,v = values[f'left_{arm}'],values[f'right_{arm}']
        for m in METRICS:
            a,b = u['beginning'][m],u['ending'][m]
            c,d = v['beginning'][m],v['ending'][m]
            item = report[arm][m]
            total = a-d
            need(item['timing_gain_left_fit']==a-b and item['timing_gain_right_fit']==c-d and
                 item['matched_gain']==total and 2*item['timing_contribution']==total+c-b and
                 item['calibration_contribution']==total-item['timing_contribution'] and
                 item['interaction']==a+d-b-c,'crossed contrasts independently reconciled')


def audit(p,study):
    protocol,prior,links = source(p,independent=True)
    pooled = defaultdict(list)
    series = points = optima = 0
    records = partitions(p,prior,links,independent=True)
    for (limits,old,training,test),row in zip(records,study['folds'],strict=True):
        need(row['days']==limits and row['test_link_count']==len(test) and row['test_segment_count']==old['test_segments'],
             'same original cohort, windows and segments')
        for side in p['forcing_sides']:
            for arm in p['arms']:
                key = f'{side}_{arm}'
                result = check_fit(training,test,row['fits'][key],old['arms'][key],side,arm,protocol,old['test_segments'])
                check_metrics(result,row['scores'][key])
                pooled[key].extend(result)
                series += 2
                points += 2*len(test)
                optima += 2
        check_decomposition(row['scores'],row['contrasts'],p['arms'])
    for name,rows in pooled.items():
        check_metrics(rows,study['pooled']['scores'][name])
        optima += 2
    check_decomposition(study['pooled']['scores'],study['pooled']['contrasts'],p['arms'])
    need(series==study['counts']['forecast_series'] and points==study['counts']['forecast_points'] and
         optima==study['counts']['continuous_minima'],'every reported trajectory and minimum reconstructed')
    return {'status':'PASS','freeze_sha256':study['freeze_sha256'],'counts':study['counts'],
            'directed_ticks_rebuilt':4*points,'independent_unrounded_trajectory_endpoints':2*points,
            'continuous_minimum_proofs':optima,'physical_clock_identified':False}
