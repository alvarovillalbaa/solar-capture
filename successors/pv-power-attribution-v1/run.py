"""Cross measured irradiance and fixed thermal inputs on one Pmax map."""

import argparse
from bisect import bisect_right
from collections import Counter
from datetime import timedelta
from fractions import Fraction as Q
import json

from source import HERE, card, digest, encoded, load, need, raw, thermal_parent


def power25(knots,g):
    need(knots[0][0]<=g<=knots[-1][0],'no irradiance extrapolation')
    upper = min(bisect_right([x for x,_ in knots],g),len(knots)-1)
    x,a = knots[upper-1]
    y,b = knots[upper]
    return a+(b-a)*(g-x)/(y-x)


def power_curve(lab,g,t):
    tref,delta,knots = lab
    return power25(knots,g)*(1+delta*(t-tref))


def admission(p,lab,left,right,estimates):
    lo,hi = p['temperature_support_degC']
    low_g,high_g = lab[2][0][0],lab[2][-1][0]
    reasons = []
    if None in (left.power,right.power):
        reasons.append('missing_power')
    if any(v is not None and v<0 for v in (left.power,right.power)):
        reasons.append('negative_power')
    if not all(low_g<=g<=high_g for g in (left.irradiance,right.irradiance)):
        reasons.append('irradiance_outside_workbook')
    if not lo<=right.temperature<=hi:
        reasons.append('measured_temperature_outside_screen')
    if not all(lo<=t<=hi for t in estimates):
        reasons.append('forecast_temperature_outside_screen')
    return reasons


def measurements(lab,left,right,thermal):
    power = {'persistence':left.power}
    temperatures = {**thermal,'fixed_25':lab[0],'measured':right.temperature}
    for side,radiation in (('origin',left.irradiance),('ending',right.irradiance)):
        for name,t in temperatures.items():
            power[f'{side}/{name}'] = power_curve(lab,radiation,t)
    residuals = {name:pred-right.power for name,pred in power.items()}
    components = {}
    for name in thermal:
        origin,ending = power[f'origin/{name}'],power[f'ending/{name}']
        reference = power['ending/measured']
        components[name] = {'irradiance':origin-ending,'temperature':ending-reference,
                            'remaining':reference-right.power}
        need(sum(components[name].values())==residuals[f'origin/{name}'],'exact signed decomposition')
    return residuals,components,{name:t-right.temperature for name,t in thermal.items()}


def error(series):
    values = list(series)
    return {'MAE':sum(map(abs,values))/len(values),'maximum_abs':max(map(abs,values)),
            'bias':sum(values)/len(values)}


def group(rows,thermal_cases):
    if not rows:
        return {'links':0,'power_W':{},'component_W':{},'temperature_K':{},'comparisons':{}}
    residuals,telescopes,temperature = zip(*(row[1:] for row in rows),strict=True)
    watts = {name:error(s[name] for s in residuals) for name in residuals[0]}
    temperature_metrics = {name:error(s[name] for s in temperature) for name in thermal_cases}
    components = {name:{part:error(row[name][part] for row in telescopes)
                        for part in telescopes[0][name]} for name in thermal_cases}
    first,second = thermal_cases
    compared = {side:dict(Counter('left_lower' if abs(row[f'{side}/{first}'])<abs(row[f'{side}/{second}']) else
                                 'right_lower' if abs(row[f'{side}/{first}'])>abs(row[f'{side}/{second}']) else
                                 'equal' for row in residuals)) for side in ('origin','ending')}
    return {'links':len(rows),'power_W':watts,'component_W':components,
            'temperature_K':temperature_metrics,'comparisons':compared}


def analyze(p,pin,lab,parent,rows,scale):
    ledger = []
    accepted = []
    refused = Counter()
    sides = p['thermal_cases']
    ids = parent['august_edges']
    vectors = [parent['predictions'][name]['forecasts'] for name in sides]
    need(len(rows)==parent['counts']['august']['literal_rows'],'unchanged complete August table')
    for i,*forecasts in zip(ids,*vectors,strict=True):
        left,right = rows[i-1:i+1]
        day = right.date.day
        need(i>0 and right.date-left.date==timedelta(seconds=300) and all(f[0]==i and len(f)==5 for f in forecasts),
             'same adjacent literal timestamps and directed forecasts')
        temps = {name:Q(sum(f[1:]),4*scale) for name,f in zip(sides,forecasts,strict=True)}
        need(None not in (left.irradiance,right.irradiance,right.temperature),'same admitted thermal rows')
        reasons = admission(p,lab,left,right,list(temps.values()))
        refused.update(reasons)
        ledger.append([i,reasons])
        if not reasons:
            accepted.append((day,*measurements(lab,left,right,temps)))
    total = group(accepted,sides)
    need(total['links']>0,'nonempty matched electrical cohort')
    blocks = [{'days':lim,**group([r for r in accepted if lim[0]<=r[0]<=lim[1]],sides)}
              for lim in p['calendar_blocks']]
    counts = {'thermal_links':len(ids),'matched_power_links':len(accepted),
              'excluded_links':len(ids)-len(accepted),'refusal_reasons':dict(refused),
              'score_roles':sum(len(r[1]) for r in accepted)}
    return {'status':'PASS','version':p['version'],'freeze_sha256':pin,
            'counts':counts,'link_ledger':ledger,'electrical_card':lab,'pooled':total,'blocks':blocks}


def main():
    from power_audit import audit

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('capture','replay','preflight'))
    parser.add_argument('--freeze-sha256')
    args = parser.parse_args()
    p = load(HERE/'protocol.json')
    previous,source,scale = thermal_parent(p)
    lab = card(p)
    if args.mode=='preflight':
        print(json.dumps({'status':'PASS','bound_thermal_links':len(source['august_edges']),
                          'characterization_knots':len(lab[2])}))
        return
    frozen,pin = HERE/'freeze.json',args.freeze_sha256
    need(digest(frozen)==pin,'externally pinned design')
    freeze=load(frozen)
    need(freeze['version']==p['version'] and freeze['before_first_calculation'],'registered computation')
    for name,sha in freeze['files_sha256'].items():
        need(digest(HERE/name)==sha,f'unchanged frozen file {name}')
    capture,out=args.mode=='capture',HERE/'results'

    def retain(name,value):
        path,record=out/f'{name}.json',encoded(value)
        if capture:
            with path.open('xb') as stream:
                stream.write(record)
        else:
            need(path.read_bytes()==record,f'exact replay {name}')

    if capture:
        out.mkdir()
        retain('first-attempt',{'freeze_sha256':pin,'exclusive':True})
    result=analyze(p,pin,lab,source,raw(p,previous),scale)
    retain('study',result)
    retain('audit',audit(p,previous,source,scale,result))
    print(json.dumps({'status':'PASS','counts':result['counts'],
                      'scientific_sha256':{key:digest(out/f'{key}.json') for key in ('study','audit')}}))


if __name__=='__main__':
    main()
