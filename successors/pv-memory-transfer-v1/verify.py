"""Rebuild the training certificates, extrapolation limits and trajectories from raw rows."""

from datetime import date
from fractions import Fraction as Q

from scoring import summaries
from source import linked, parent_modules


def require(condition, name):
    if not condition:
        raise ValueError(name)


def costs(pair, side, memory):
    left,right = pair
    force = left if side=='left' else right
    innovation = right.backside-memory*left.backside-(1-memory)*force.air
    return (force.G,-force.wind),innovation


def scan_band(calibration, evaluation, error):
    """Scan by increasing response, with ordinal ranks for forcing coordinates."""
    points = [point for point,_ in calibration]+evaluation
    ranks = [{v:i for i,v in enumerate(sorted({t[k] for t in points}))} for k in (0,1)]

    def coordinates(point):
        x,y = point
        return ranks[0][x], ranks[1][y]

    ordered = sorted((d,*coordinates(p)) for p,d in calibration)
    descending = list(reversed(ordered))

    def lower(point):
        x,y = coordinates(point)
        return next((max(Q(0),d-error) for d,xx,yy in descending if xx<=x and yy<=y),Q(0))

    def upper(point):
        x,y = coordinates(point)
        return next((d+error for d,xx,yy in ordered if x<=xx and y<=yy),None)

    cap = max(upper(p) for p,_ in calibration)
    limits = []
    n_open = 0
    for point in evaluation:
        low,high = lower(point),upper(point)
        if high is None:
            high = cap
            n_open += 1
        limits.append((low,high))
    return cap,n_open,limits


def trajectory(links, side, memory, bands, report, scale):
    last_id = None
    ends = None
    resets = 0
    for pair,(low,high),forecast in zip(links,bands,report,strict=True):
        left,right = pair
        if left.source_row!=last_id:
            ends = [left.backside,left.backside]
            resets += 1
        ambient = (left if side=='left' else right).air
        ends = [ambient+memory*(old-ambient)+drive for old,drive in zip(ends,(low,high),strict=True)]
        index,*limits = forecast
        require(index==right.source_row,'forecast row order')
        for exact,a,b in zip(ends,limits[::2],limits[1::2],strict=True):
            require(a<=scale*exact<=b and b-a<=16,'outward enclosure of exact trajectory')
        last_id = index
    return resets


def fit_certificate(calibration, side, arm, card, protocol):
    _,_,audit = parent_modules()
    rho,budget = Q(card['coefficient']),Q(card['training_error_K'])
    ceiling = Q(protocol['memory_upper_closed'])
    require(0<=rho<=ceiling and budget>=0,'memory or residual domain')
    if arm=='steady':
        require(rho==0,'steady coefficient')
    raw_at = {right.source_row:(left,right) for left,right in calibration}
    supports = []
    for ids in card['active_training_rows']:
        intercept,slope = audit.bounds(raw_at,side,ids,normalized=False,ordered=True)
        require(intercept+rho*slope==budget,'train-only supporting inequality')
        supports.append(slope)
    require(supports,'required supporting inequality')
    if arm=='memory':
        sufficient = (max(supports)>=0 if rho==0 else min(supports)<=0 if rho==ceiling else
                      min(supports)<=0<=max(supports))
        require(sufficient,'support does not prove the closed-domain minimum')
    return rho,budget,len(supports)


def run(protocol, study):
    ledger,links = linked(protocol, independent=True)
    require(study['row_ledger']==ledger and study['admitted_edge_ids']==[b.source_row for _,b in links],
            'literal source and adjacency accounting')
    scale = protocol['forecast_ticks_per_K']
    support_count = forecast_checks = train_checks = 0
    rolling = []
    tested = []
    for limits,fold in zip(protocol['test_day_ranges_inclusive'],study['folds'],strict=True):
        start = date(2018,7,limits[0])
        stop = date(2018,7,limits[1])
        training,test = [],[]
        for left,right in links:
            day = date.fromisoformat(right.label.split('T')[0])
            if day<start:
                training.append((left,right))
            elif day<=stop:
                test.append((left,right))
        train_ids = [r.source_row for _,r in training]
        test_ids = [r.source_row for _,r in test]
        require(fold['test_days']==limits and fold['training_edge_ids']==train_ids and fold['test_edge_ids']==test_ids,
                'strict time partition')
        require(max(train_ids)<min(test_ids) and not (set(tested)&set(test_ids)), 'no future or repeated test links')
        tested.extend(test_ids)
        forecasts = {'persistence':fold['persistence']}
        resets = trajectory(test,'left',Q(1),[(Q(0),Q(0))]*len(test),forecasts['persistence'],scale)
        forecast_checks += 2*len(test)
        require(resets==fold['test_segments'],'initial-state accounting')
        for side in protocol['forcing_modes']:
            for arm in ('steady','memory'):
                key = f'{side}_{arm}'
                card = fold['arms'][key]
                rho,budget,supports = fit_certificate(training,side,arm,card,protocol)
                training_samples = [costs(pair,side,rho) for pair in training]
                at_train = [p for p,_ in training_samples]
                forcing = (left if side=='left' else right for left,right in test)
                at_test = [(row.G,-row.wind) for row in forcing]
                cap,open_cases,band = scan_band(training_samples,at_train+at_test,budget)
                require(open_cases==card['queries_without_training_successor'] and cap==Q(card['cap_scaled_rise_K']),
                        'training support and cap on new forcing')
                for (_,target),(lo,hi) in zip(training_samples,band[:len(training)],strict=True):
                    require(0<=lo<=hi<=cap and target-budget<=lo<=hi<=target+budget,'all training-strip inequalities')
                remaining = band[len(training):]
                require(all(0<=lo<=hi<=cap for lo,hi in remaining),'ordered extension interval')
                support_count += supports
                train_checks += len(training)
                forecasts[key] = card['forecasts']
                observed_resets = trajectory(test,side,rho,remaining,forecasts[key],scale)
                forecast_checks += 2*len(test)
                require(observed_resets==resets,'same evaluation segment starts')
        require(fold['summary']==summaries([(test,forecasts)],scale),'per-fold metrics')
        rolling.append((test,forecasts))
    require(len(tested)==protocol['cohort']['test_links'] and study['summary']==summaries(rolling,scale),
            'pooled chronological results')
    return {'status':'PASS','freeze_sha256':study['freeze_sha256'],'counts':study['counts'],
            'raw_thermal_fields_reopened':4*len(ledger),'exact_trajectory_endpoints':forecast_checks,
            'training_strip_checks':train_checks,'supporting_lines_checked':support_count,
            'strict_train_test_separation':True,'future_weather_in_right_only':True}
