"""Independent CSV/Decimal reconstruction and centered cross-product audit."""
import argparse
from collections import Counter
import csv
from datetime import datetime
from decimal import Decimal,localcontext
from fractions import Fraction as F
import hashlib
import io
import record


def parse(path,label):
    text=path.read_text(encoding='utf-8-sig');head='seqno,date,temperature,irradiance,i_sc,v_oc,i_mp,v_mp,p_mp'
    marker=text.rindex('\n'+head)+1;prefix=text[:marker];body=text[marker:]
    definitions=prefix[prefix.index('column,dtype,units'):];defs=[row for row in csv.reader(io.StringIO(definitions)) if row]
    expected=head.split(',');assert [r[0] for r in defs[1:]]==expected
    assert [r[2] for r in defs[1:]]==['','','°C','W/m²','A','V','A','V','W']
    assert '\nname: '+label+'\n' in prefix and 'source: NREL mPERT data set' in prefix
    rows=[r for r in csv.reader(io.StringIO(body)) if r];assert rows[0]==expected and len(rows)==19
    result=[]
    for i,raw in enumerate(rows[1:]):
        assert len(raw)==9 and int(raw[0])==i;tokens=dict(zip(expected,raw,strict=True))
        values={k:F(Decimal(v)) for k,v in tokens.items() if k!='date'};datetime.strptime(tokens['date'],'%Y-%m-%d %H:%M:%S')
        result.append({'source_row':i,'source_tokens':tokens,'temperature_C':values['temperature'],'irradiance_W_m2':values['irradiance'],'p_mp_W':values['p_mp']})
    assert len({(r['temperature_C'],r['irradiance_W_m2']) for r in result})==18 and all(r['p_mp_W']>0 for r in result)
    return result


def sqrt_interval(x):
    assert x>=0
    with localcontext() as ctx:
        ctx.prec=120;n=int((Decimal(x.numerator)/Decimal(x.denominator)).sqrt()*Decimal(2**80))
    scale=2**80
    while F(n,scale)**2>x:n-=1
    while F(n+1,scale)**2<=x:n+=1
    a=F(n,scale);b=a if a*a==x else F(n+1,scale)
    assert a*a<=x<=b*b and b-a<=F(1,scale);return [a,b]


def summarize(rows):
    if not rows:return None
    n=len(rows);signed=sum(r['relative_residual'] for r in rows);absolute=sum(abs(r['relative_residual']) for r in rows);squared=sum(r['relative_residual']**2 for r in rows)
    return {'rows':n,'mean_relative_residual':signed/n,'mean_absolute_relative_residual':absolute/n,'mean_square_relative_residual':squared/n,
        'RMS_relative_residual_interval':sqrt_interval(squared/n),'maximum_absolute_relative_residual':max(abs(r['relative_residual']) for r in rows)}


def reconstruct(spec,inputs):
    rows=parse(record.HERE/spec['local_path'],spec['module']);cal=[r for r in rows if r['irradiance_W_m2']==1000]
    assert len(cal)==3 and {r['temperature_C'] for r in cal}=={25,50,65}
    anchor=next(r['p_mp_W'] for r in cal if r['temperature_C']==25)
    squared=sum((r['temperature_C']-25)**2 for r in cal);opposite=sum((r['temperature_C']-25)*(anchor-r['p_mp_W']) for r in cal)
    gamma=-opposite/(anchor*squared);within=F(-1,100)<=gamma<=0
    payload={'module':spec['module'],'irradiance_W_m2':'1000','rows':[{'temperature_C':r['temperature_C'],'p_mp_W':r['p_mp_W']} for r in cal]}
    fit={'nominal_W':anchor,'gamma_per_K':gamma,'normal_equation_numerator':-opposite,'normal_equation_temperature_square_sum_K2':squared,
        'calibration_payload_sha256':hashlib.sha256(record.encoded(payload)).hexdigest(),'within_legacy_gamma_domain':within}
    points=[];lookup={(r['temperature_C'],r['irradiance_W_m2']):r for r in rows}
    for row in rows:
        g,t,p=row['irradiance_W_m2'],row['temperature_C'],row['p_mp_W'];role='CALIBRATION' if g==1000 else 'QUALIFICATION'
        if within:
            assert 0<=g<=2000 and -60<=t<=120
            factor=g/F(1000) if g>125 else g*g/F(125000);prediction=max(F(0),anchor*factor*(1+gamma*(t-25)))
            values={'status':'SCORED','predicted_W':prediction,'residual_W':prediction-p,'relative_residual':prediction/p-1}
        else:values={'status':'GAMMA_OUTSIDE_LEGACY_DOMAIN','predicted_W':None,'residual_W':None,'relative_residual':None}
        points.append({**row,'role':role,**values})
    grid=[];contrasts=[]
    for t in map(F,inputs['temperatures_C']):
        for g in map(F,inputs['irradiances_W_m2']):
            present=[r for r in rows if r['temperature_C']==t and r['irradiance_W_m2']==g]
            grid.append({'temperature_C':t,'irradiance_W_m2':g,'role':'CALIBRATION' if g==1000 else 'QUALIFICATION',
                'status':'PUBLISHED' if present else 'NOT_REPORTED','source_row':present[0]['source_row'] if present else None})
            if t==25 or g==1000:continue
            if not present:status='TARGET_NOT_REPORTED';contrast=None
            elif (t,F(1000)) not in lookup:status='TEMPERATURE_REFERENCE_NOT_REPORTED';contrast=None
            else:
                A=lookup[t,g]['p_mp_W'];B=lookup[F(25),F(1000)]['p_mp_W'];C=lookup[F(25),g]['p_mp_W'];D=lookup[t,F(1000)]['p_mp_W']
                contrast=(A*B-C*D)/(C*D);status='COMPLETE_RECTANGLE'
            contrasts.append({'temperature_C':t,'irradiance_W_m2':g,'status':status,'contrast_exact':contrast})
    return {'module':spec['module'],'source_path':spec['local_path'],'source_sha256':record.sha(record.HERE/spec['local_path']),
        'calibration_source_rows':[r['source_row'] for r in cal],'calibration_payload':payload,'fit':fit,'grid':grid,'points':points,'contrasts':contrasts,
        'summaries':{role:summarize([r for r in points if r['role']==role and r['status']=='SCORED']) for role in ['CALIBRATION','QUALIFICATION']},
        'no_metadata_coefficients_imported':True,'date_labels_are_not_UTC_windows':True,'calibration_qualification_points_disjoint':True}


def verify(study,pin):
    record.checked(pin);inputs=record.load(record.HERE/'inputs.json');modules=[reconstruct(spec,inputs) for spec in inputs['modules']]
    assert study['modules']==record.pack(modules)
    points=[r for m in modules for r in m['points']];contrasts=[r for m in modules for r in m['contrasts']];grid=[r for m in modules for r in m['grid']]
    by=[]
    for g in map(F,inputs['irradiances_W_m2']):by.append({'irradiance_W_m2':g,'role':'CALIBRATION' if g==1000 else 'QUALIFICATION',
        'summary':summarize([r for r in points if r['irradiance_W_m2']==g and r['status']=='SCORED'])})
    counts={'source_module_labels':len(modules),'published_rows':len(points),'source_numeric_cells':len(points)*8,'calibration_rows':sum(r['role']=='CALIBRATION' for r in points),
        'qualification_rows':sum(r['role']=='QUALIFICATION' for r in points),'point_statuses':dict(Counter(r['status'] for r in points)),
        'grid_slots':len(grid),'grid_statuses':dict(Counter(r['status'] for r in grid)),'contrast_slots':len(contrasts),'contrast_statuses':dict(Counter(r['status'] for r in contrasts))}
    assert study['counts']==counts and study['by_irradiance']==record.pack(by) and study['Git_tree_chain']==record.trees()
    assert study['version']==record.VERSION and study['status']=='PASS' and study['freeze_sha256']==pin
    assert study['source_binding_sha256']==record.sha(record.HERE/'source-binding.json') and study['acquisition_sha256']==record.sha(record.HERE/'acquisition.json')
    for k in ['physical_validation','physical_uncertainty_bounds','independent_lab_or_specimen_authentication','untouched_empirical_holdout',
        'metadata_fit_parameters_imported','thermal_or_optical_parameters_identified','annual_energy_or_material_superiority','native_API_admission']:assert study[k] is False,k
    assert study['new_measurements']==0 and study['operating_authority']=='none'
    return {'version':record.VERSION,'status':'PASS','freeze_sha256':pin,'study_sha256':record.sha(record.HERE/'results/study.json'),'counts':counts,
        'source_numeric_cells_reconstructed':len(points)*8,'source_date_labels_retained':len(points),'calibration_normal_equations_rebuilt':len(modules),
        'primary_model_or_study_imported':False,'shared_IO_Git_checks_and_written_point_model':True,'independent_source_or_physical_validation':False,
        'arithmetic':'Separate CSV/Decimal-to-Fraction source parsing,opposite-sign normal equation,centered rectangle cross-products and Decimal-seeded/exact-corrected square-root intervals.'}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['capture','replay']);p.add_argument('--freeze-sha256',required=True);p.add_argument('--study-sha256',required=True);p.add_argument('--audit-sha256');a=p.parse_args()
    assert record.sha(record.HERE/'results/study.json')==a.study_sha256;obj=verify(record.load(record.HERE/'results/study.json'),a.freeze_sha256);path=record.HERE/'results/audit.json'
    if a.mode=='capture':record.write(path,obj)
    elif record.sha(path)!=a.audit_sha256 or path.read_bytes()!=record.encoded(obj):raise ValueError('exact audit replay')
    print({'status':'PASS','mode':a.mode,'sha256':record.sha(path),'counts':obj['counts']})
