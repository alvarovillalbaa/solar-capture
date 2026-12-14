"""Actual full-report/root corruptions and derived FND-01 payload bindings."""
import argparse
import copy
from datetime import datetime,timezone
from pathlib import Path
import sys
OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/mean-ambiguity-v1';OUT=OWNER/'docs/results/2026/11-20'
sys.path.insert(0,str(STAGE));sys.path.insert(0,str(OWNER.parent/'research-contracts/src'))
import mean_records as record
import mean_audit as domain
FREEZE='782f697e0711bcc3e30d8ecea9e0505219b2e404fabb4cfb0e648e6853669281'
def negative(check=False):
    p=record.checked(FREEZE);original=record.load(STAGE/'results/study.json');_,proofs=record.read_roots(STAGE/'results/roots.json.gz');domain.verify(original,proofs,p,FREEZE)
    def first(ps):return next(row for row in ps if row)
    def false_upper(d,ps):row=first(ps);row[5]=row[6]=125*2**24
    def false_clip(d,ps):row=next(row for row in ps if row and row[7]>=0);row[7]=row[8]=0
    mutations=[('missing-site',lambda d,ps:d['sites'].pop()),('source-hash-forged',lambda d,ps:d['sites'][0].update(raw_POA_sha256='0'*64)),
        ('wrong-irradiance-unit',lambda d,ps:d['units'].update(effective_irradiance='W')),
        ('fan-import-erased',lambda d,ps:d['model_cards_exact'].update(fan='0')),
        ('actual-subhourly-PV-promotion',lambda d,ps:d.update(actual_subhourly_PV_enclosed=True)),
        ('physical-class-promotion',lambda d,ps:d['limits'].append('Physical within-hour weather and cooling qualified.')),
        ('missing-hour-certificate',lambda d,ps:ps.pop()),('false-lower-contact',lambda d,ps:first(ps).__setitem__(0,0)),
        ('false-upper-contact',false_upper),('false-clipping-support',false_clip),
        ('paired-profile-gain-forged',lambda d,ps:d['sites'][0]['total']['energy_microWh'].__setitem__('gain_pulse1',[0,0])),
        ('annual-minimum-overstated',lambda d,ps:d['sites'][0]['years'][0]['energy_microWh'].__setitem__('baseline_minimum',[0,0]))]
    checks=[]
    for name,mutate in mutations:
        fake=copy.deepcopy(original);altered=copy.deepcopy(proofs);mutate(fake,altered);assert fake!=original or altered!=proofs
        raw=record.encoded(altered);fake['root_payload_sha256']=record.digest(raw);fake['root_payload_bytes']=len(raw)
        try:domain.verify(fake,altered,p,FREEZE)
        except (AssertionError,ValueError,KeyError,TypeError) as e:checks.append({'case':name,'rejected':True,'structured_errors':[{'code':'mean_moment_domain_rejection','exception_type':type(e).__name__}]})
        else:raise AssertionError('forgery accepted:'+name)
    result={'status':'PASS','positive_baseline_verified':True,'complete_report_corruptions_refused':len(checks),'checks':checks,'study_sha256':record.sha(STAGE/'results/study.json'),'checker_sha256':record.sha(Path(__file__))};path=OUT/'mean-ambiguity-negative-reports.json'
    if check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','complete_report_corruptions_refused':len(checks)})
def contracts(check=False):
    from research_contracts import validate,verify_payloads
    record.checked(FREEZE);path=OUT/'mean-ambiguity-fnd.json';created=record.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    specs=[('freeze',STAGE/'freeze.json'),('source-binding',STAGE/'source-binding.json'),('study',STAGE/'results/study.json'),('roots',STAGE/'results/roots.json.gz'),('audit',STAGE/'results/audit.json'),('analysis',OUT/'mean-ambiguity-analysis.json')]
    units={'power':'W','energy':'Wh','effective_irradiance':'W/m2','temperature':'degree Celsius'};artifacts=[];checks=[]
    def errors(obj):
        found=validate(obj,'artifact',root=OWNER)+verify_payloads(obj,root=OWNER)
        if obj['units']!=units:found+=[{'code':'mean_ambiguity_units','path':'units'}]
        return found
    for name,payload in specs:
        obj={'schema_version':'0.1.0','artifact_id':'EN-01:mean-ambiguity:1.0.0:'+name,'project_id':'EN-01','artifact_type':'MeanForcingMomentEvidence','producer_version':'sha256:'+FREEZE,
            'payload_schema':'en01/mean-ambiguity/'+name+'/1.0.0','payload_path':str(payload.relative_to(OWNER)),'payload_sha256':record.sha(payload),'units':units,'evidence_class':'derived',
            'provenance':{'created_at':created,'producer_revision':'sha256:'+FREEZE,'source_refs':['urn:sha256:'+FREEZE,'urn:sha256:'+record.sha(STAGE/'source-binding.json')],'parent_artifact_ids':[]},
            'limitations':['Same78840accepted mean-POAhours,nine site-years and two invented equipment cards;no new dataset,source acquisition,measurement,protected holdout or empirical validation.',
                'Moment bounds cover a relaxed scalar effective-signal class at fixed hourly air/wind in an instantaneous steady model. They do not recover component weather,joint moments,thermal inertia or actual subhourly PV.',
                'Per-arm infimum/supremum brackets retain their numerical gaps and fan zero-input nonattainment. Marginal-difference gain bounds are not sharp joint optima.',
                'Common paired profiles preserve the same effective mean. Sign sensitivity is model aggregation nonidentifiability,not physical cooling benefit,feasible switching,startup/dwell or an operational controller.',
                'Source manifests,written equations,Fraction primitives and integer aggregation/serialization are shared. Separate source parsing,2x2balance and root/dual checks are not formal proof or independent physics.',
                'All old sources,outcomes and failures remain. No physical identification,hardware,publication,recovered-laptop merge or operating authority. FND identity is not scientific acceptance.']}
        assert not errors(obj),errors(obj);target=OUT/('mean-ambiguity-'+name+'.artifact.json')
        if check:assert target.read_bytes()==record.encoded(obj)
        else:record.write(target,obj)
        artifacts.append({'path':target.name,'sha256':record.sha(target)})
        for kind in ['hash','producer','units']:
            fake=copy.deepcopy(obj)
            if kind=='hash':fake['payload_sha256']='0'*64
            elif kind=='producer':fake['producer_version']='main'
            else:fake['units']['energy']='kWh'
            found=errors(fake);assert found;checks.append({'artifact':name,'tamper':kind,'rejected':True,'structured_errors':found})
    result={'status':'PASS','created_at':created,'artifacts':artifacts,'checks':checks,'structured_tamper_refusals':len(checks),'new_dataset_claimed':False,'FND_source_changed':False}
    if check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','FND_artifacts':len(artifacts),'structured_tamper_refusals':len(checks)})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['negative','contracts']);p.add_argument('--check',action='store_true');a=p.parse_args();globals()[a.mode](a.check)
