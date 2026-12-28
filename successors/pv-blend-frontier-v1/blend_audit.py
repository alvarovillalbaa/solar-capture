"""Independent raw-row, sublevel and convexity certificates for the blend."""

from collections import Counter
from datetime import date
from fractions import Fraction as Q
from itertools import chain, pairwise

from blend_source import admit, need, verify


def size_bound(value, scale):
    q,r = divmod(value.numerator*scale,value.denominator)
    return q,q+bool(r)


def rebuild(training, test, card, arm, previous):
    memory,error,_ = verify.fit_certificate(training,'left',arm,card,previous)
    samples = [verify.costs(pair,'left',memory) for pair in training]
    queries = [(left.G,-left.wind) for left,_ in training+test]
    cap,opened,bands = verify.scan_band(samples,queries,error)
    scale = previous['forecast_ticks_per_K']
    need(cap==Q(card['cap_scaled_rise_K']) and opened==card['queries_without_training_successor'],
         'same fitted source range')
    predictions = []
    for links,limits in ((training,bands[:len(training)]),(test,bands[len(training):])):
        last = None
        traces = []
        for (left,right),pair in zip(links,limits,strict=True):
            if left.source_row!=last:
                state = size_bound(left.backside,scale)*2
            drift = [(1-memory)*left.air+delta for delta in pair]
            updated = []
            for i,(point,prior) in enumerate(zip((drift[0],drift[0],drift[1],drift[1]),state,strict=True)):
                limits = size_bound(point+memory*Q(prior,scale),scale)
                updated.append(limits[i%2])
            state = tuple(updated)
            last = right.source_row
            traces.append([last,*state])
        predictions.append(traces)
    need(predictions[1]==card['forecasts'],'independently rebuilt held-out weather trajectories')
    return predictions


def metric(rows, weight):
    r = [abs(a+b*weight) for a,b in rows]
    return {'weight':weight,'MAE_K':sum(r)/len(r),'maximum_K':max(r)}


def max_interval(rows, cap):
    lower,upper = Q(0),Q(1)
    for a,b in rows:
        if b>0:
            lower,upper = max(lower,(-cap-a)/b),min(upper,(cap-a)/b)
        elif b<0:
            lower,upper = max(lower,(cap-a)/b),min(upper,(-cap-a)/b)
        elif abs(a)>cap:
            return None
        if lower>upper:
            return None
    return lower,upper


def median(rows):
    terms = sorted((-a/b,abs(b)) for a,b in rows if b)
    remaining = sum(weight for _,weight in terms)/2
    for w,mass in terms:
        remaining -= mass
        if remaining<=0:
            return min(Q(1),max(Q(0),w))
    return Q(0)


def minimum_cap(rows, cap):
    interval = max_interval(rows,cap)
    need(interval is not None,'attainable minimum cap')
    middle = sum(interval)/2
    slopes = []
    for a,b in rows:
        if a+b*middle==cap:
            slopes.append(b)
        if a+b*middle==-cap:
            slopes.append(-b)
    need(slopes and (middle==0 or min(slopes)<=0) and (middle==1 or max(slopes)>=0),
         'opposing active constraints prove minimum cap')


def smallest_at_mae(rows, cap, median_weight):
    """Locate the left crossing by evaluating the original absolute errors."""
    peaks = sorted({Q(0),median_weight}|{-a/b for a,b in rows if b and 0<-a/b<median_weight})
    lo,hi = 0,len(peaks)-1
    def loss(w):
        return sum(abs(a+b*w) for a,b in rows)/len(rows)
    if loss(peaks[0])<=cap:
        return Q(0)
    need(loss(peaks[-1])<=cap,'attainable mean in median interval')
    while hi-lo>1:
        mid = (hi+lo)//2
        if loss(peaks[mid])<=cap:
            hi = mid
        else:
            lo = mid
    a,b = peaks[lo],peaks[hi]
    Ya,Yb = loss(a),loss(b)
    return a+(Ya-cap)*(b-a)/(Ya-Yb)


def at_cap(groups, centers, cap):
    score = Q(0)
    for rows,center in zip(groups,centers,strict=True):
        band = max_interval(rows,cap)
        need(band is not None,'checked feasible frontier value')
        a,b = band
        w = min(b,max(a,center))
        score += sum(abs(q+w*m) for q,m in rows)
    return score/sum(map(len,groups))


def check_curve(groups, curve, individual_minima, checks):
    centers = [median(rows) for rows in groups]
    initial = curve[0][0]
    need(initial==max(individual_minima), 'complete feasible cap domain')
    for (a,lower),(b,upper) in pairwise(curve):
        need(a<b and lower>=upper,'ordered frontier pieces')
        need(at_cap(groups,centers,(a+b)/2)==(lower+upper)/2,'convex frontier interior contact')
        checks['frontier_midpoint_contacts'] += 1
    for cap,witness in curve:
        need(at_cap(groups,centers,cap)==witness,'convex frontier endpoint contact')
        checks['frontier_endpoints'] += 1
    global_min = sum(metric(rows,w)['MAE_K']*len(rows) for rows,w in zip(groups,centers,strict=True))
    need(curve[-1][1]==global_min/sum(map(len,groups)),'frontier constant tail')
    return centers


def smallest_cap(curve, mean_limit):
    for i,(cap,error) in enumerate(curve):
        if error<=mean_limit:
            if i:
                x,y = curve[i-1]
                return cap-(cap-x)*(mean_limit-error)/(y-error)
            return cap
    raise ValueError('no attainable steady MAE')


def check_choices(rows, curve, reports, center):
    steady = metric(rows,Q(0))
    cap = smallest_cap(curve,steady['MAE_K'])
    expected = (('minimax_at_steady_mae',cap,steady['MAE_K']),
                ('mae_at_steady_worst',steady['maximum_K'],at_cap([rows],[center],steady['maximum_K'])))
    for name,worst,mean in expected:
        band = max_interval(rows,worst)
        earliest = max(band[0],smallest_at_mae(rows,mean,center))
        actual = metric(rows,earliest)
        need(actual==reports[name] and actual['MAE_K']<=mean and actual['maximum_K']<=worst,
             'exact guarded choice and deterministic tie')


def verify_blend(protocol, report):
    previous,source,links = admit(protocol,independent=True)
    scale = previous['forecast_ticks_per_K']
    checks = Counter()
    scored_lists = []
    group_rows = []
    caps = []
    for limits,known,new in zip(protocol['folds'],source['folds'],report['folds'],strict=True):
        lo,hi = (date(2018,7,n) for n in limits)
        training = []
        test = []
        for pair in links:
            ending = date.fromisoformat(pair[1].label.split('T')[0])
            if ending<lo:
                training.append(pair)
            elif ending<=hi:
                test.append(pair)
        train_ids,test_ids = ([right.source_row for _,right in part] for part in (training,test))
        need(known['training_edge_ids']==train_ids and known['test_edge_ids']==test_ids and max(train_ids)<min(test_ids)
             and new['days']==limits and new['links']==[len(training),len(test)],'independent time partition')
        p,q = (rebuild(training,test,known['arms'][f'left_{arm}'],arm,previous) for arm in ('steady','memory'))
        rows = []
        for part,s,m in zip((training,test),p,q,strict=True):
            residuals = [(Q(sum(a[1:]),4*scale)-right.backside,Q(sum(b[1:])-sum(a[1:]),4*scale))
                         for (_,right),a,b in zip(part,s,m,strict=True)]
            rows.append(residuals)
        past,later = rows
        for rows,name,choice in ((past,'training_frontier','trained_weights'),(later,'test_frontier','retrospective')):
            curve = new[name]
            minimum_cap(rows,curve[0][0])
            center, = check_curve([rows],curve,[curve[0][0]],checks)
            check_choices(rows,curve,new[choice],center)
        caps.append(new['test_frontier'][0][0])
        weights = {'steady':Q(0),'memory':Q(1),**{k:r['weight'] for k,r in new['trained_weights'].items()}}
        expected = {key:metric(later,w) for key,w in weights.items()}
        need(expected==new['test_scores'],'frozen prefix choice on strictly later observations')
        scored_lists.append(expected)
        group_rows.append(later)
        checks['reconstructed_path_points'] += 2*(len(past)+len(later))
    counts = [len(r) for r in group_rows]
    configs = report['pooled']
    for name,result in configs['scores'].items():
        total = sum(n*f[name]['MAE_K'] for n,f in zip(counts,scored_lists,strict=True))
        worst = max(f[name]['maximum_K'] for f in scored_lists)
        need(result=={'MAE_K':total/sum(counts),'maximum_K':worst},'independent pooled causal score')
    joined = list(chain.from_iterable(group_rows))
    shared = configs['shared_retrospective']
    curve = shared['frontier']
    minimum_cap(joined,curve[0][0])
    center, = check_curve([joined],curve,[curve[0][0]],checks)
    check_choices(joined,curve,shared['guarded_choices'],center)
    separate = configs['separate_retrospective']
    centers = check_curve(group_rows,separate['frontier'],caps,checks)
    for name,cap in (('minimax_at_steady_mae',smallest_cap(separate['frontier'],configs['scores']['steady']['MAE_K'])),
                     ('mae_at_steady_worst',configs['scores']['steady']['maximum_K'])):
        recorded = separate['guarded_choices'][name]
        points = [metric(rows,w) for rows,w in zip(group_rows,recorded['weights'],strict=True)]
        need(all(0<=x['weight']<=1 for x in points),'all oracle weights in domain')
        mean = sum(a['MAE_K']*n for a,n in zip(points,counts,strict=True))/sum(counts)
        worst = max(a['maximum_K'] for a in points)
        need(worst<=cap and mean==at_cap(group_rows,centers,cap) and
             recorded['MAE_K']==mean and recorded['maximum_K']==worst,'separate weights attain pooled envelope')
    need(sum(counts)==protocol['cohort']['test_links'],'all test observations audited')
    return {'status':'PASS','freeze_sha256':report['freeze_sha256'],'counts':report['counts'],'checks':dict(checks)}
