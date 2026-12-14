"""All accepted hourly means;compact optimization proofs and exact logical replay."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import time
import mean_records as record
from mean_totals import Aggregate
import mean_model as model

def execute(pin,p,state):
    parent,manifests=record.manifests();legacy=record.module('record',record.PARENT/'record.py');source=record.module('_mean_primary_source',record.PARENT/'source.py')
    cards=model.old.cards(legacy.load(record.OWNER/'configs/designs.json',decimal=True));assert {k:str(v) for k,v in cards.items()}==parent['model_cards_exact']
    sites=[];proofs=[];counts=Counter();began=time.monotonic()
    for site,path,prior in manifests:
        total=Aggregate();years={};months={}
        for start,stamp,values,metadata in source.windows(path.read_bytes(),prior.read_bytes(),site):
            state.update(site_id=site['id'],time=stamp,completed_hours=counts['source_hours']);roots,cert=model.hour(values,cards);proofs.append(roots)
            for group in [total,years.setdefault(start.year,Aggregate()),months.setdefault((start.year,start.month),Aggregate())]:group.push(stamp,values,roots,cert)
            counts['source_hours']+=1;counts['arm_hour_optimum_enclosures']+=2;counts['common_mean_pulse_witnesses']+=2;counts['illuminated_mean_hours' if roots else 'zero_mean_hours']+=1
            if roots:counts['lower_contact_brackets']+=2;counts['upper_contact_kind_'+str(roots[4])]+=1;counts['clipping_peak_supports']+=roots[7]>=0
            assert time.monotonic()-began<p['phase_wall_seconds'],'primary phase wall cap'
        sites.append({'site_id':site['id'],'raw_POA_sha256':record.sha(path),'horizontal_sha256':record.sha(prior),'total':total.result(),'years':[{'year':y,**a.result()} for y,a in sorted(years.items())],
            'months':[{'year':y,'month':m,**a.result()} for (y,m),a in sorted(months.items())]})
        print({'site':site['id'],'hours':total.hours},flush=True)
    raw=record.encoded(proofs);assert counts['source_hours']==len(proofs)==78840
    return {'status':'PASS','version':record.VERSION,'freeze_sha256':pin,'source_binding_sha256':record.sha(record.HERE/'source-binding.json'),'sites':sites,'counts':dict(counts),
        'model_cards_exact':{k:str(v) for k,v in cards.items()},'root_payload_sha256':record.digest(raw),'root_payload_bytes':len(raw),'limits':p['limits'],'units':{'power':'W','energy':'Wh','effective_irradiance':'W/m2','temperature':'degree Celsius'},
        'new_measurements':0,'actual_subhourly_weather_recovered':False,'actual_subhourly_PV_enclosed':False,'operating_authority':'none'},raw

def main():
    parser=argparse.ArgumentParser();parser.add_argument('mode',choices=['capture','replay']);parser.add_argument('--freeze-sha256',required=True);parser.add_argument('--study-sha256');a=parser.parse_args();p=record.checked(a.freeze_sha256);target=record.HERE/'results/study.json';data=record.HERE/'results/roots.json.gz';state={}
    try:
        if a.mode=='replay':assert record.sha(target)==a.study_sha256
        result,raw=execute(a.freeze_sha256,p,state);record.checked(a.freeze_sha256)
        if a.mode=='capture':record.write_roots(data,raw);record.write(target,result)
        else:assert target.read_bytes()==record.encoded(result) and record.read_roots(data)[0]==raw,'exact logical primary replay'
        print({'status':'PASS','sha256':record.sha(target),'counts':result['counts']})
    except Exception as e:
        fail=record.HERE/('results/first-failure-primary-'+a.mode+'.json')
        if not fail.exists():record.write(fail,{'status':'FAIL','type':type(e).__name__,'reason':str(e),'progress':state})
        raise
if __name__=='__main__':main()
