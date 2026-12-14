"""Published matrix parsing,calibration-only DC fit and separability checks."""
import csv
from datetime import datetime
from fractions import Fraction as Q
import hashlib
import io
from math import isqrt
import re
import record

FIELDS=['seqno','date','temperature','irradiance','i_sc','v_oc','i_mp','v_mp','p_mp']
UNITS=['','','°C','W/m²','A','V','A','V','W']
GRID=[(15,100),(25,100),(15,200),(25,200),(25,400),(50,400),(25,600),(50,600),(65,600),(25,800),(50,800),(65,800),(25,1000),(50,1000),(65,1000),(25,1100),(50,1100),(65,1100)]
NUMBER=re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z')


def parse(raw,name):
    text=raw.decode('utf-8-sig');header=','.join(FIELDS)
    if len(raw)>131072 or text.count(header)!=1:raise ValueError('bounded unique data table')
    metadata,body=text.split(header);definition_header='column,dtype,units'
    if metadata.count(definition_header)!=1:raise ValueError('column definitions')
    pre,defs=metadata.split(definition_header);definitions=list(csv.reader(io.StringIO(definition_header+defs),skipinitialspace=False))
    definitions=[r for r in definitions if r]
    if definitions[0]!=['column','dtype','units'] or [r[0] for r in definitions[1:]]!=FIELDS or [r[2] for r in definitions[1:]]!=UNITS:raise ValueError('source units/column inventory')
    if '\nname: '+name+'\n' not in pre or 'source: NREL mPERT data set' not in pre:raise ValueError('publisher label/source')
    observations=[]
    for i,r in enumerate(csv.DictReader(io.StringIO(header+body))):
        if list(r)!=FIELDS or None in r.values() or r['seqno']!=str(i):raise ValueError('source row inventory')
        if any(not NUMBER.fullmatch(r[k]) for k in FIELDS if k!='date'):raise ValueError('numeric source grammar')
        datetime.strptime(r['date'],'%Y-%m-%d %H:%M:%S')
        t,g=Q(r['temperature']),Q(r['irradiance']);p=Q(r['p_mp'])
        if t.denominator!=1 or g.denominator!=1 or p<=0:raise ValueError('nominal source coordinates/positive power')
        observations.append({'source_row':i,'source_tokens':r,'temperature_C':t,'irradiance_W_m2':g,'p_mp_W':p})
    coordinates=[(int(r['temperature_C']),int(r['irradiance_W_m2'])) for r in observations]
    if len(coordinates)!=len(GRID) or set(coordinates)!=set(GRID):raise ValueError('complete unique published18point pattern')
    return observations


def calibrate(payload):
    if set(payload)!= {'module','irradiance_W_m2','rows'} or Q(payload['irradiance_W_m2'])!=1000:raise ValueError('calibration feature whitelist')
    rows=payload['rows']
    if any(set(r)!= {'temperature_C','p_mp_W'} for r in rows):raise ValueError('calibration columns only')
    rows=[(Q(r['temperature_C']),Q(r['p_mp_W'])) for r in rows];anchors=[p for t,p in rows if t==25]
    if len(anchors)!=1 or anchors[0]<=0 or len({t for t,p in rows})!=len(rows):raise ValueError('unique STC anchor and temperature rows')
    nominal=anchors[0];den=sum((t-25)**2 for t,p in rows)
    if den<=0:raise ValueError('identifiable temperature slope')
    numerator=sum((t-25)*(p-nominal) for t,p in rows);gamma=numerator/(nominal*den)
    return {'nominal_W':nominal,'gamma_per_K':gamma,'normal_equation_numerator':numerator,'normal_equation_temperature_square_sum_K2':den,
        'calibration_payload_sha256':hashlib.sha256(record.encoded(payload)).hexdigest(),'within_legacy_gamma_domain':Q('-.01')<=gamma<=0}


def predict(g,t,fit):
    if not 0<=g<=2000 or not -60<=t<=120 or not fit['within_legacy_gamma_domain']:raise ValueError('legacy point-value domain')
    light=g if g>125 else Q(1,125)*g*g
    return max(Q(0),fit['nominal_W']*light/1000*(1+fit['gamma_per_K']*(t-25)))


def root_bounds(x):
    if x<0:raise ValueError('nonnegative square root')
    s=2**80;n=isqrt(x.numerator*s*s//x.denominator);lo=Q(n,s);return [lo,lo if lo*lo==x else Q(n+1,s)]


def scores(rows):
    if not rows:return None
    e=[r['relative_residual'] for r in rows];n=len(e)
    return {'rows':n,'mean_relative_residual':sum(e)/n,'mean_absolute_relative_residual':sum(map(abs,e))/n,
        'mean_square_relative_residual':sum(v*v for v in e)/n,'RMS_relative_residual_interval':root_bounds(sum(v*v for v in e)/n),
        'maximum_absolute_relative_residual':max(map(abs,e))}


def build(spec,inputs):
    observations=parse((record.HERE/spec['local_path']).read_bytes(),spec['module']);lookup={(r['temperature_C'],r['irradiance_W_m2']):r for r in observations}
    cal=[r for r in observations if r['irradiance_W_m2']==1000]
    payload={'module':spec['module'],'irradiance_W_m2':'1000','rows':[{'temperature_C':r['temperature_C'],'p_mp_W':r['p_mp_W']} for r in cal]}
    fit=calibrate(payload);points=[];contrasts=[];grid=[]
    for t in map(Q,inputs['temperatures_C']):
        for g in map(Q,inputs['irradiances_W_m2']):
            row=lookup.get((t,g));grid.append({'temperature_C':t,'irradiance_W_m2':g,'role':'CALIBRATION' if g==1000 else 'QUALIFICATION',
                'status':'PUBLISHED' if row is not None else 'NOT_REPORTED','source_row':None if row is None else row['source_row']})
            if t==25 or g==1000:continue
            if row is None:contrast={'status':'TARGET_NOT_REPORTED','contrast_exact':None}
            elif (t,Q(1000)) not in lookup:contrast={'status':'TEMPERATURE_REFERENCE_NOT_REPORTED','contrast_exact':None}
            else:
                value=row['p_mp_W']*lookup[Q(25),Q(1000)]['p_mp_W']/(lookup[Q(25),g]['p_mp_W']*lookup[t,Q(1000)]['p_mp_W'])-1
                contrast={'status':'COMPLETE_RECTANGLE','contrast_exact':value}
            contrasts.append({'temperature_C':t,'irradiance_W_m2':g,**contrast})
    for row in observations:
        g,t,p=row['irradiance_W_m2'],row['temperature_C'],row['p_mp_W'];role='CALIBRATION' if g==1000 else 'QUALIFICATION'
        if fit['within_legacy_gamma_domain']:
            predicted=predict(g,t,fit);result={'status':'SCORED','predicted_W':predicted,'residual_W':predicted-p,'relative_residual':(predicted-p)/p}
        else:result={'status':'GAMMA_OUTSIDE_LEGACY_DOMAIN','predicted_W':None,'residual_W':None,'relative_residual':None}
        points.append({**row,'role':role,**result})
    summaries={role:scores([r for r in points if r['role']==role and r['status']=='SCORED']) for role in ['CALIBRATION','QUALIFICATION']}
    return {'module':spec['module'],'source_path':spec['local_path'],'source_sha256':record.sha(record.HERE/spec['local_path']),
        'calibration_source_rows':[r['source_row'] for r in cal],'calibration_payload':payload,'fit':fit,'grid':grid,'points':points,'contrasts':contrasts,'summaries':summaries,
        'no_metadata_coefficients_imported':True,'date_labels_are_not_UTC_windows':True,'calibration_qualification_points_disjoint':True}
