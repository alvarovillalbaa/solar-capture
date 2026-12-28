"""Full-result corruption controls and FND source-point split manifests."""
import argparse
import copy
from datetime import datetime,timezone
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/iec-matrix-v1';OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));sys.path.insert(0,str(OWNER.parent/'research-contracts/src'));import record;import audit
FREEZE='144b67dd05ceabf88b156b07878b0badd122d71b950ce848a50644061a8d59b9'


def negative(check=False):
    original=record.load(STAGE/'results/study.json');audit.verify(original,FREEZE)
    mutations=[('missing-module',lambda d:d['modules'].pop()),('missing-point',lambda d:d['modules'][0]['points'].pop()),('missing-grid-slot',lambda d:d['modules'][0]['grid'].pop()),
        ('missing-contrast',lambda d:d['modules'][0]['contrasts'].pop()),('calibration-role',lambda d:d['modules'][0]['points'][0].update(role='CALIBRATION')),
        ('qualification-feature-injection',lambda d:d['modules'][0]['calibration_payload'].update(qualification_power='1')),
        ('temperature-slope',lambda d:d['modules'][0]['fit'].update(gamma_per_K='0')),('source-power-token',lambda d:d['modules'][0]['points'][0]['source_tokens'].update(p_mp='0')),
        ('prediction',lambda d:d['modules'][0]['points'][0].update(predicted_W='0')),
        ('RMS-enclosure',lambda d:d['modules'][0]['summaries']['QUALIFICATION'].update(RMS_relative_residual_interval=['0','0'])),
        ('missing-slot-imputation',lambda d:next(r for r in d['modules'][0]['grid'] if r['status']=='NOT_REPORTED').update(status='PUBLISHED',source_row=0)),
        ('physical-promotion',lambda d:d.update(physical_validation=True))]
    checks=[]
    for label,change in mutations:
        fake=copy.deepcopy(original);change(fake)
        try:audit.verify(fake,FREEZE)
        except (AssertionError,ValueError,KeyError) as e:checks.append({'case':label,'rejected':True,'exception_type':type(e).__name__})
        else:raise AssertionError('forgery accepted:'+label)
    result={'status':'PASS','complete_report_corruptions_refused':len(checks),'checks':checks,'checker_sha256':record.sha(Path(__file__)),'study_sha256':record.sha(STAGE/'results/study.json')}
    path=OUT/'iec-matrix-negative-reports.json'
    if check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','complete_report_corruptions_refused':len(checks)})


def contracts(check=False):
    from research_contracts import validate,verify_payloads
    record.checked(FREEZE);s=record.load(STAGE/'results/study.json');acq=record.load(STAGE/'acquisition.json');receipt=OUT/'iec-matrix-fnd.json'
    created=record.load(receipt)['created_at'] if check else datetime.now(timezone.utc).isoformat();prefix='successors/iec-matrix-v1/'
    units={'irradiance':'W/m2','temperature':'degC','temperature_difference':'K','power':'W','current':'A','voltage':'V','gamma':'1/K','relative_error':'1'}
    modules={m['source_path']:m for m in s['modules']};specs=[]
    for r in acq['rows']:
        label=modules[r['local_path']]['module'] if r['local_path'] in modules else {'raw/LICENSE':'license','raw/README.md':'repository-readme','raw/data-readme.md':'data-readme'}[r['local_path']]
        specs.append((label,prefix+r['local_path'],'literature'))
    specs += [(n,path,'derived') for n,path in [('freeze',prefix+'freeze.json'),('source-binding',prefix+'source-binding.json'),('acquisition',prefix+'acquisition.json'),
        ('study',prefix+'results/study.json'),('audit',prefix+'results/audit.json'),('analysis','docs/results/2026/11-19/iec-matrix-analysis.json')]]
    artifacts=[];datasets=[];checks=[];by_label={}
    limits=['Author-repackaged corrected laboratory tables,not original NREL workbooks or raw instrument traces.20publisher labels do not establish independently authenticated physical specimens.',
        'All20matrix bodies exposed before freeze.60calibration and300qualification points are disjoint conditions within shared source matrices,not independent empirical campaigns.',
        'Only1000W/m2calibration powers/temperatures fit the nominal rating and gamma;metadata coefficients do not enter prediction. Missing matrix/contrast cells remain absent.',
        'Source histories,corrections and forward-sweep/preconditioning caveats remain in raw metadata. Printed residuals/contrasts and RMS arithmetic bounds are not physical uncertainty or identified error causes.',
        'Attribution: NREL,Sandia Labs,CFV Solar source measurements;Anton Driesse/PV Performance Labs2019repackaging. GPLv3 repository license retained;data-specific rights inheritance unresolved,redistribution requires review.',
        'No annual energy,material ranking,optical/thermal identification,native weather/API admission,hardware or operating authority.']
    def errors(obj,kind):
        found=validate(obj,kind,root=OWNER)+verify_payloads(obj,root=OWNER)
        if kind=='artifact' and obj['units']!=units:found+=[{'code':'iec_matrix_units','path':'units'}]
        return found
    for label,payload,evidence in specs:
        obj={'schema_version':'0.1.0','artifact_id':'EN-01:iec-matrix:1.0.0:'+label,'project_id':'EN-01','artifact_type':'ModuleMatrixPointEvidence','producer_version':'sha256:'+FREEZE,
            'payload_schema':'en01/iec-matrix/'+label+'/1.0.0','payload_path':payload,'payload_sha256':record.sha(OWNER/payload),'units':units,'evidence_class':evidence,
            'provenance':{'created_at':created,'producer_revision':'sha256:'+FREEZE,'source_refs':['https://github.com/adriesse/pvpltools-python/tree/7618782d59335f91305b93f1be21a47a7569df0b/data/nrel_mpert'],'parent_artifact_ids':[]},'limitations':limits}
        assert not errors(obj,'artifact'),errors(obj,'artifact');path=OUT/('iec-matrix-'+label+'.artifact.json')
        if check:assert path.read_bytes()==record.encoded(obj)
        else:record.write(path,obj)
        artifacts.append({'path':path.name,'sha256':record.sha(path)});by_label[label]=obj
        for kind in ['hash','producer','units']:
            fake=copy.deepcopy(obj)
            if kind=='hash':fake['payload_sha256']='0'*64
            elif kind=='producer':fake['producer_version']='main'
            else:fake['units']['gamma']='K'
            found=errors(fake,'artifact');assert found;checks.append({'id':label,'kind':'artifact','tamper':kind,'rejected':True,'structured_errors':found})
    for m in s['modules']:
        a=by_label[m['module']];source=next(r['source_path'] for r in acq['rows'] if r['local_path']==m['source_path'])
        obj={'schema_version':'0.1.0','dataset_id':'EN-01:iec-matrix:1.0.0:dataset:'+m['module'],'project_id':'EN-01',
            'payload':{'artifact_id':a['artifact_id'],'sha256':a['payload_sha256'],'hash_scope':'payload','locator':a['payload_path']},
            'source_url':'https://github.com/adriesse/pvpltools-python/blob/7618782d59335f91305b93f1be21a47a7569df0b/'+source,
            'source_version':'7618782d59335f91305b93f1be21a47a7569df0b;sha256:'+a['payload_sha256'],'accessed_on':'2026-11-19','evidence_class':'literature',
            'rights':{'status':'unresolved','basis':'Repository declares GPLv3;original workbook/data-specific rights inheritance not independently reviewed. Original license,author attribution and source notes retained.','allowed_uses':[],'redistribution':'requires_review'},
            'sensitivity':'public_nonpersonal','row_count':18,'splits':[{'name':role.lower(),'record_ids':[m['module']+':source-row:'+str(p['source_row']) for p in m['points'] if p['role']==role]} for role in ['CALIBRATION','QUALIFICATION']],
            'split_policy':{'grouping_key':'source_module_label_and_lab_campaign;not_independent_physical_draw','time_policy':'Naive source lab-date labels retained;no UTC windows,chronological holdout or annual weighting.',
                'deduplication_policy':'All18source rows retained;three1000W/m2calibration rows and15other qualification rows are disjoint within each source label.',
                'holdout_access_policy':'All matrices exposed before numeric freeze. No untouched empirical holdout or cross-laboratory validation.'},'parent_dataset_ids':[],'limitations':limits}
        assert not errors(obj,'dataset'),errors(obj,'dataset');path=OUT/('iec-matrix-'+m['module']+'.dataset.json')
        if check:assert path.read_bytes()==record.encoded(obj)
        else:record.write(path,obj)
        datasets.append({'path':path.name,'sha256':record.sha(path)})
        for kind in ['hash','row-count','overlapping-splits']:
            fake=copy.deepcopy(obj)
            if kind=='hash':fake['payload']['sha256']='0'*64
            elif kind=='row-count':fake['row_count']=17
            else:fake['splits'][1]['record_ids'][0]=fake['splits'][0]['record_ids'][0]
            found=errors(fake,'dataset');assert found;checks.append({'id':m['module'],'kind':'dataset','tamper':kind,'rejected':True,'structured_errors':found})
    result={'status':'PASS','created_at':created,'artifacts':artifacts,'datasets':datasets,'structured_tamper_refusals':len(checks),'checks':checks,
        'calibration_locators':60,'qualification_locators':300,'rights_status':'unresolved','redistribution':'requires_review','physical_validation':False,'new_primary_measurements':0,'FND_source_changed':False}
    if check:assert receipt.read_bytes()==record.encoded(result)
    else:record.write(receipt,result)
    print({'status':'PASS','artifacts':len(artifacts),'datasets':len(datasets),'structured_tamper_refusals':len(checks)})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['negative','contracts']);p.add_argument('--check',action='store_true');a=p.parse_args();globals()[a.mode](a.check)
