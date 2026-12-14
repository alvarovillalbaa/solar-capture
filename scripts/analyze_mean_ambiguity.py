"""Complete period/arm tables and paired same-mean contrasts from pinned audits."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys
OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/mean-ambiguity-v1';OUT=OWNER/'docs/results/2026/11-20'
sys.path.insert(0,str(STAGE));import mean_records as record
FREEZE='782f697e0711bcc3e30d8ecea9e0505219b2e404fabb4cfb0e648e6853669281'
COLUMNS={
 'mean-ambiguity-energy.csv':['site_id','period','year','month','arm','hours','minimum_lower_microWh','minimum_upper_microWh','maximum_lower_microWh','maximum_upper_microWh','minimum_gap_microWh','maximum_gap_microWh','range_lower_microWh','range_upper_microWh','constant0_lower_microWh','constant0_upper_microWh','constant1_lower_microWh','constant1_upper_microWh','pulse0_lower_microWh','pulse0_upper_microWh','pulse1_lower_microWh','pulse1_upper_microWh'],
 'mean-ambiguity-gain.csv':['site_id','period','year','month','optical_endpoint','constant_lower_microWh','constant_upper_microWh','pulse_lower_microWh','pulse_upper_microWh','change_lower_microWh','change_upper_microWh','constant_sign','pulse_sign','strict_negative_to_positive','outer_gain_lower_microWh','outer_gain_upper_microWh']}
def sign(pair):return 'POSITIVE' if pair[0]>0 else 'NEGATIVE' if pair[1]<0 else 'ZERO' if pair==[0,0] else 'UNRESOLVED'
def outward(value,upper=False,places=6):
    x=Q(value)*10**places;n=x.__ceil__() if upper else x.__floor__();return ('-' if n<0 else '')+str(abs(n)//10**places)+'.'+str(abs(n)%10**places).zfill(places)
def periods(site):
    yield 'total',{},site['total']
    for row in site['years']:yield 'year',{'year':row['year']},row
    for row in site['months']:yield 'month',{'year':row['year'],'month':row['month']},row
def analyze():
    p=record.checked(FREEZE);report=record.load(STAGE/'results/study.json');audit=record.load(STAGE/'results/audit.json');raw,roots=record.read_roots(STAGE/'results/roots.json.gz')
    assert report['status']==audit['status']=='PASS' and audit['study_sha256']==record.sha(STAGE/'results/study.json') and audit['summary']==report['counts'] and len(roots)==78840
    assert record.digest(raw)==report['root_payload_sha256'] and len(raw)==report['root_payload_bytes'] and record.encoded(roots)==raw
    parent,_=record.manifests();lookup={s['site_id']:s for s in parent['sites']};tables={n:[] for n in COLUMNS};years=[];gains=[]
    for site in report['sites']:
        for period,identity,row in periods(site):
            energy=row['energy_microWh'];prefix=[site['site_id'],period,identity.get('year',''),identity.get('month','')]
            for arm in ['baseline','cooling']:
                mn,mx=energy[arm+'_minimum'],energy[arm+'_maximum'];minimum_gap=mn[1]-mn[0];maximum_gap=mx[1]-mx[0];assert minimum_gap>=0 and maximum_gap>=0
                width=[mx[0]-mn[1],mx[1]-mn[0]];values=[*prefix,arm,row['hours'],*mn,*mx,minimum_gap,maximum_gap,*width,*energy[arm+'_constant0'],*energy[arm+'_constant1'],*energy[arm+'_pulse0'],*energy[arm+'_pulse1']]
                name='mean-ambiguity-energy.csv';tables[name].append(dict(zip(COLUMNS[name],values,strict=True)))
                if period=='year':
                    old=next(v for v in lookup[site['site_id']]['years'] if v['year']==row['year'])['energy_microWh'][arm]['net_AC_W']
                    assert mn[0]<=old[0]<=old[1]<=mx[1]
                    years.append({'site_id':site['site_id'],'year':row['year'],'arm':arm,'minimum_kWh_outward':[outward(Q(mn[0],10**9)),outward(Q(mn[1],10**9),True)],
                        'maximum_kWh_outward':[outward(Q(mx[0],10**9)),outward(Q(mx[1],10**9),True)],'range_lower_kWh_outward':outward(Q(width[0],10**9)),
                        'minimum_gap_microWh':minimum_gap,'maximum_gap_microWh':maximum_gap,'within_1Wh_optimum_gap':max(minimum_gap,maximum_gap)<=p['annual_optimum_gap_target_microWh']})
            for j in [0,1]:
                constant,pulse=energy['gain_constant'+str(j)],energy['gain_pulse'+str(j)];change=[pulse[0]-constant[1],pulse[1]-constant[0]];reverse=constant[1]<0<pulse[0]
                values=[*prefix,j,*constant,*pulse,*change,sign(constant),sign(pulse),reverse,*energy['gain_outer']];name='mean-ambiguity-gain.csv';tables[name].append(dict(zip(COLUMNS[name],values,strict=True)))
                if period=='year':
                    old=next(v for v in lookup[site['site_id']]['years'] if v['year']==row['year'])['paired_endpoint_gain_microWh'][j];assert constant==old
                    gains.append({'site_id':site['site_id'],'year':row['year'],'optical_endpoint':j,'constant_kWh_outward':[outward(Q(constant[0],10**9)),outward(Q(constant[1],10**9),True)],
                        'pulse_kWh_outward':[outward(Q(pulse[0],10**9)),outward(Q(pulse[1],10**9),True)],'constant_sign':sign(constant),'pulse_sign':sign(pulse),'strict_negative_to_positive':reverse})
    payloads={}
    for name,rows in tables.items():
        stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=COLUMNS[name],lineterminator='\n');writer.writeheader();writer.writerows(rows);payloads[name]=stream.getvalue().encode()
    result={'status':'PASS','version':record.VERSION,'pins':{n:record.sha(STAGE/n) for n in ['freeze.json','source-binding.json','results/study.json','results/audit.json','results/roots.json.gz']},'counts':report['counts'],'audit_counts':audit['counts'],
        'annual_arm_views':years,'annual_paired_profiles':gains,'annual_summary':{'arm_views':len(years),'paired_endpoint_views':len(gains),'within_1Wh_optimum_gap':sum(r['within_1Wh_optimum_gap'] for r in years),
            'strict_cooling_gain_sign_reversals':sum(r['strict_negative_to_positive'] for r in gains),'constant_signs':dict(Counter(r['constant_sign'] for r in gains)),'pulse_signs':dict(Counter(r['pulse_sign'] for r in gains))},
        'root_payload_sha256':record.digest(raw),'root_payload_bytes':len(raw),'CSV':{n:{'sha256':hashlib.sha256(v).hexdigest(),'data_rows':len(tables[n])} for n,v in payloads.items()},
        'shared_gain_optimum_claimed':False,'limits':p['limits'],'new_measurements':0,'actual_subhourly_PV_enclosed':False,'operating_authority':'none'}
    return result,tables,payloads
def main(check):
    result,_,payloads=analyze();payloads['mean-ambiguity-analysis.json']=record.encoded(result)
    for name,raw in payloads.items():
        path=OUT/name
        if check:assert path.read_bytes()==raw,name
        else:
            with path.open('xb') as f:f.write(raw)
    print({'status':'PASS','annual_summary':result['annual_summary'],'annual_arms':result['annual_arm_views'],'gains':result['annual_paired_profiles']})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');main(p.parse_args().check)
