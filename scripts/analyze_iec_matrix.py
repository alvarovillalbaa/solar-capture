"""Exact complete tables,outward displays and native scalar DC parity."""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/iec-matrix-v1';OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));sys.path.insert(0,str(OWNER/'src'));import record
FREEZE='144b67dd05ceabf88b156b07878b0badd122d71b950ce848a50644061a8d59b9'
STUDY='340d06f24c1ae47133e867c2e00a12a034fb848e8b6d1c0733ad794ceb92bcee'
AUDIT='d91beb035709c67dbf1cea38c296331d1446b2a7f34e0661e6c8df8112dfda9d'


def display(pair,scale=Q(1)):
    lo,hi=[Q(x)*scale for x in pair];n=10**6;a=lo.numerator*n//lo.denominator;b=-((-hi.numerator*n)//hi.denominator)
    def fmt(x):return ('-' if x<0 else '')+str(abs(x)//n)+'.'+str(abs(x)%n).zfill(6)
    return [fmt(a),fmt(b)]


def csv_bytes(rows):
    f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows);return f.getvalue().encode()


def metric(row,summary):
    if summary is None:return dict(row,rows=0,mean_relative_residual='',MARE_percent_lower_out6='',MARE_percent_upper_out6='',RMS_percent_lower_out6='',RMS_percent_upper_out6='',maximum_percent_lower_out6='',maximum_percent_upper_out6='')
    row=dict(row,rows=summary['rows'],mean_relative_residual=summary['mean_relative_residual'])
    for key,field in [('MARE','mean_absolute_relative_residual'),('RMS','RMS_relative_residual_interval'),('maximum','maximum_absolute_relative_residual')]:
        pair=summary[field] if key=='RMS' else [summary[field]]*2
        row[key+'_percent_lower_out6'],row[key+'_percent_upper_out6']=display(pair,Q(100))
    return row


def analyze():
    from solar_capture.model import power_at_temperature
    record.checked(FREEZE);assert record.sha(STAGE/'results/study.json')==STUDY and record.sha(STAGE/'results/audit.json')==AUDIT
    s=record.load(STAGE/'results/study.json');modules=[];points=[];grid=[];contrasts=[];irr=[];parity=[];scored=[]
    for m in s['modules']:
        modules.append(metric({'module':m['module'],'nominal_W_exact':m['fit']['nominal_W'],'gamma_per_K_exact':m['fit']['gamma_per_K'],
            'calibration_rows':len(m['calibration_source_rows']),'calibration_payload_sha256':m['fit']['calibration_payload_sha256']},m['summaries']['QUALIFICATION']))
        for p in m['points']:
            points.append({'module':m['module'],'source_row':p['source_row'],'date_label':p['source_tokens']['date'],'temperature_C_exact':p['temperature_C'],
                'irradiance_W_m2_exact':p['irradiance_W_m2'],'p_mp_W_exact':p['p_mp_W'],'i_sc_A_token':p['source_tokens']['i_sc'],'v_oc_V_token':p['source_tokens']['v_oc'],
                'i_mp_A_token':p['source_tokens']['i_mp'],'v_mp_V_token':p['source_tokens']['v_mp'],'role':p['role'],'status':p['status'],
                'predicted_W_exact':p['predicted_W'] if p['predicted_W'] is not None else '',
                'residual_W_exact':p['residual_W'] if p['residual_W'] is not None else '',
                'relative_residual_exact':p['relative_residual'] if p['relative_residual'] is not None else ''})
            if p['status']=='SCORED':
                native=power_at_temperature(float(Q(p['irradiance_W_m2'])),float(Q(p['temperature_C'])),{'nominal_W':float(Q(m['fit']['nominal_W'])),'gamma_per_K':float(Q(m['fit']['gamma_per_K']))})
                error=abs(native-float(Q(p['predicted_W'])))/max(1,abs(native));assert error<=1e-12;parity.append(error)
                if p['role']=='QUALIFICATION':scored.append((m,p))
        grid += [{'module':m['module'],**{k:'' if v is None else v for k,v in r.items()}} for r in m['grid']]
        contrasts += [{'module':m['module'],**{k:'' if v is None else v for k,v in r.items()}} for r in m['contrasts']]
    for r in s['by_irradiance']:irr.append(metric({'irradiance_W_m2':r['irradiance_W_m2'],'role':r['role']},r['summary']))
    table_contrasts=[Q(r['contrast_exact']) for m in s['modules'] for r in m['contrasts'] if r['status']=='COMPLETE_RECTANGLE']
    worst_m,worst=max(scored,key=lambda p:abs(Q(p[1]['relative_residual'])))
    source=(STAGE/worst_m['source_path']).read_text(encoding='utf-8-sig')
    example={'selection':'Posthoc maximum absolute relative residual among all qualification rows;no exclusion or subsequent tuning.',
        'module':worst_m['module'],'source_row':worst['source_row'],'irradiance_W_m2':worst['irradiance_W_m2'],'temperature_C':worst['temperature_C'],
        'source_p_mp_W':worst['p_mp_W'],'predicted_W_exact':worst['predicted_W'],'predicted_W_out6':display([worst['predicted_W']]*2),
        'absolute_relative_residual_percent_out6':display([abs(Q(worst['relative_residual']))]*2,Q(100)),
        'source_forward_sweep_15C_caveat_present':'At 15°C, measured only with forward I-V curve' in source,
        'physical_error_cause_identified':False}
    tables={'iec-matrix-modules.csv':modules,'iec-matrix-points.csv':points,'iec-matrix-grid.csv':grid,'iec-matrix-contrasts.csv':contrasts,'iec-matrix-irradiance.csv':irr}
    payloads={n:csv_bytes(v) for n,v in tables.items()}
    result={'version':record.VERSION,'status':'PASS','pins':{'freeze':FREEZE,'study':STUDY,'audit':AUDIT},'counts':s['counts'],'module_display':modules,'irradiance_display':irr,
        'complete_rectangle_zero_contrasts':sum(x==0 for x in table_contrasts),'contrast_percent_envelope_out6':display([min(table_contrasts),max(table_contrasts)],Q(100)),
        'illustrative_worst_point':example,'native_scalar_parity':{'points':len(parity),'maximum_normalized_binary64_difference':max(parity),'gate':1e-12,'native_function_source_sha256':record.sha(OWNER/'src/solar_capture/model.py'),'full_native_API_admission':False},
        'CSV':{n:{'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'rows':len(tables[n])} for n,b in payloads.items()},
        'new_measurements':0,'physical_validation':False,'physical_uncertainty_bounds':False,'annual_energy_or_material_superiority':False,
        'scope':'All corrected published source points and missing Cartesian/rectangle slots,with1000W/m2-only anchored calibration. Exact printed arithmetic,not raw instrument or independent physical validation.'}
    return result,tables,payloads


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args();obj,tables,payloads=analyze();payloads['iec-matrix-analysis.json']=record.encoded(obj)
    for n,b in payloads.items():
        if a.check:assert (OUT/n).read_bytes()==b,n
        else:
            with (OUT/n).open('xb') as f:f.write(b)
    print({'status':'PASS','CSV_rows':sum(len(v) for v in tables.values()),'CSV_cells':sum(len(r) for rows in tables.values() for r in rows),
        'native_scalar_parity_points':obj['native_scalar_parity']['points'],'worst_point':obj['illustrative_worst_point']})
