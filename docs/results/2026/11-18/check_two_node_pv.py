"""Postcapture provenance, refusals, interchange and exact table readback.

This presentation/check helper is outside all scientific freezes.
"""
import argparse
from collections import Counter
from copy import deepcopy
import csv
from datetime import datetime,timezone
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[4];OUT=Path(__file__).resolve().parent
STAGE=OWNER/'successors/two-node-pv-v1.0.2'
FREEZE='2eed62fa02b1c84f4f8e1b506805d610f70c1db14e21dc90286b4d13e56d9cce'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):return json.loads(path.read_bytes())
def write(name,value):
    with (OUT/name).open('x') as f:json.dump(value,f,sort_keys=True,indent=2,allow_nan=False);f.write('\n')
def table(name,rows):
    with (OUT/name).open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    with (OUT/name).open(newline='') as f:observed=list(csv.DictReader(f))
    assert observed==[{k:str(v) for k,v in row.items()} for row in rows],name
    return {'rows':len(rows),'cells_reopened':sum(map(len,rows)),'sha256':sha(OUT/name)}
def direction(value,guard):return 'above_display_guard' if value>guard else 'below_display_guard' if value < -guard else 'within_display_guard'


def main():
    parser=argparse.ArgumentParser();parser.add_argument('mode',choices=['refusals','fnd','presentation','native-fnd'])
    parser.add_argument('--study-sha256',required=True);parser.add_argument('--audit-sha256',required=True);args=parser.parse_args()
    assert sha(STAGE/'freeze.json')==FREEZE and sha(STAGE/'results/study.json')==args.study_sha256 and sha(STAGE/'results/independent.json')==args.audit_sha256
    sys.path.insert(0,str(STAGE));import study
    p,cases,baseline=study.checked(FREEZE);report=study.load(STAGE/'results/study.json');independent=study.load(STAGE/'results/independent.json')
    assert report['status']==independent['status']=='PASS'
    stages=[OWNER/'successors'/name for name in ['two-node-pv-v1','two-node-pv-v1.0.1','two-node-pv-v1.0.2']]
    before={str(f.relative_to(OWNER)):(sha(f),str(f.stat().st_mtime_ns)) for stage in stages for f in stage.rglob('*') if f.is_file() and '__pycache__' not in f.parts}
    if args.mode=='refusals':
        import audit
        checks=[]
        def variant(name,fn):
            bad=deepcopy(report);fn(bad)
            try:audit.check(bad,p,cases,baseline)
            except ValueError as exc:checks.append({'mutation':name,'denied':True,'reason':str(exc)})
            else:raise AssertionError('mutation not refused:'+name)
        variant('run_row_removed',lambda v:v['rows'].pop())
        variant('physical_validation_promoted',lambda v:v.__setitem__('physical_validation',True))
        variant('cell_back_calibration_invented',lambda v:v.__setitem__('calibrated_cell_back_mapping',True))
        variant('proxy_promoted_to_thermal_extraction',lambda v:v.__setitem__('back_proxy_changes_thermal_extraction',True))
        variant('source_case_binding_forged',lambda v:v['rows'][0].__setitem__('source_case_sha256','0'*64))
        variant('capacity_not_preserved',lambda v:v['rows'][0]['result'].__setitem__('front_capacity_J_m2K',1.))
        variant('sampled_extrema_promoted_to_continuous_bounds',lambda v:v['rows'][0]['result'].__setitem__('sampled_extrema_are_continuous_bounds',True))
        variant('primary_balance_record_changed',lambda v:v['balance_checks'][0].__setitem__('status','FAIL'))
        ledger=deepcopy(next(r['result']['summary'] for r in report['rows'] if abs(r['result']['summary']['transfer_J'])>1.))
        ledger['transfer_J']=0.;ratios=audit.decimal_balance(ledger);assert max(ratios)>p['balance_gross_normalized_tolerance']
        write('two-node-pv-refusals.json',{'status':'PASS','complete_payload_refusals':checks,
              'separate_single_ledger_control':{'mutation':'omit_internal_transfer','detected':True,'front_back_global_electrical_normalized_residuals':ratios},
              'scope':'Eight immediate complete-report admission failures and one separate Decimal node-ledger control;the first full audit executes96independent references. No claim of a formal checker.'})
    elif args.mode=='fnd':
        sys.path.insert(0,str(OWNER.parent/'research-contracts/src'));from research_contracts import validate
        envelopes=[];parent='EN-01:c0fa4965d69f9bc9001c7817dd36f618891c36955eb3f079a35c0c738ff2a1ea'
        for stage in stages:
            version=load(stage/'protocol.json')['version'];tag=stage.name.replace('two-node-pv-','')
            for kind,name in [('study','study.json'),('audit','independent.json')]:
                payload=load(stage/'results'/name);identity='EN-01:two-node-pv:'+version.rsplit('/',1)[1]+':'+kind
                obj={'schema_version':'0.1.0','artifact_id':identity,'artifact_type':'TwoNodePVThermal'+kind.title(),'project_id':'EN-01','producer_version':version,'evidence_class':'derived',
                     'payload_path':str((stage/'results'/name).relative_to(OWNER)),'payload_sha256':sha(stage/'results'/name),
                     'payload_schema':version.replace('/two-node-pv/','/two-node-pv-'+kind+'/'),
                     'units':{'temperature':'K','time':'s','energy':'J','capacity_per_aperture':'J/m2/K','conductance_per_aperture':'W/m2/K'},
                     'provenance':{'created_at':datetime.now(timezone.utc).isoformat(),'producer_revision':'sha256:'+sha(stage/'model.py'),
                                   'source_refs':['urn:sha256:'+sha(stage/'freeze.json'),'urn:sha256:'+sha(stage/'source-contract.json')],
                                   'parent_artifact_ids':[parent if kind=='study' else 'EN-01:two-node-pv:'+version.rsplit('/',1)[1]+':study']},
                     'limitations':['Authored two-node proxy,not a calibrated physical layer stack or measured cell/back sensor mapping. Same32exposed inputs;no new observation,holdout or annual inference.',
                                    'Total heat capacity and combined convection preserved;internal transfer cancels globally. Rear-temperature electrical readout is diagnostic only,not a different thermal plant.',
                                    'Reported extrema are sampled. Numerical refinement and independent Heun agreement are not continuous bounds,formal proofs or empirical uncertainty.',
                                    'Earlier1.0.0 and1.0.1numerical failures remain false and immutable. Payload numerical status is '+payload['status']+'.',
                                    'No physical/material qualification,operating authority,new dependency,source export,fresh-install proof,publication or recovered-data merge.',
                                    'FND validates structural/raw integrity,not physical truth or numerical acceptance.']}
                assert not validate(obj,'artifact',root=OWNER)
                path=f'two-node-pv-{tag}-{kind}.artifact.json';write(path,obj);envelopes.append({'path':path,'sha256':sha(OUT/path),'payload_numerical_status':payload['status']})
            parent='EN-01:two-node-pv:'+version.rsplit('/',1)[1]+':study'
        checks=[]
        for key,value in [('payload_sha256','0'*64),('payload_path','../escape.json'),('schema_version','99')]:
            bad=deepcopy(obj);bad[key]=value;errors=validate(bad,'artifact',root=OWNER);assert errors;checks.append({'mutation':key,'denied':True,'errors':errors})
        write('two-node-pv-fnd.json',{'status':'PASS','envelopes':envelopes,'tamper_denials':checks,'runtime':sys.version,'base_python311_FND_executed':False,'physical_validation':False})
    elif args.mode=='native-fnd':
        sys.path.insert(0,str(OWNER.parent/'research-contracts/src'));from research_contracts import validate,validate_bundle
        docs={};count=0
        for file in sorted((OWNER/'results/contracts').glob('*.json')):
            if file.name=='weather-index.json':continue
            kind='artifact' if file.stem.endswith('-artifact') else 'result' if file.stem.endswith('-result') else file.stem
            obj=load(file);assert not validate(obj,kind,root=OWNER),(file,validate(obj,kind,root=OWNER));count+=1;docs[file.name]=obj
        for name,obj in docs.items():
            if name.endswith('-result.json'):
                experiment=docs['experiment.json'];bundle={'artifact':docs['weather-artifact.json'],'dataset':docs['dataset.json'],'experiment':experiment,'result':obj,
                     'bindings':{'protocol':{'locator':'protocols/study.json','sha256':experiment['protocol_sha256']},'dependency_lock':{'locator':'environment.json','sha256':experiment['dependency_lock_sha256']}}}
                assert not validate_bundle(bundle,root=OWNER)
        write('two-node-pv-native-fnd.json',{'status':'PASS','envelopes':count,'linked_result_bundles':sum(name.endswith('-result.json') for name in docs),'scope':'Read-only existing native envelopes and payloads;no annual study or new source export recomputed.'})
    else:
        rows=[];contrasts=[];case_index={c['case_id']:c for c in cases}
        for row in report['rows']:
            assert row['status']=='COMPLETED';case=case_index[row['case_id']];base=baseline[row['case_id']];summary=row['result']['summary']
            assert row['source_case_sha256']==study.digest(case) and row['isothermal_source_row_sha256']==study.digest(base)
            record={key:row[key] for key in ['case_id','conductance_W_m2K','front_capacity_fraction_exact','step_s','source_case_sha256','isothermal_source_row_sha256','status']}
            for key in ['final_front_K','final_back_K','sampled_min_front_K','sampled_max_front_K','sampled_min_back_K','sampled_max_back_K','sampled_min_gap_K','sampled_max_gap_K',
                        'dc_J','net_export_J','storage_front_J','storage_back_J','storage_J','transfer_J','back_proxy_dc_bias_J','back_proxy_net_export_bias_J',
                        'front_balance_residual_J','back_balance_residual_J','global_balance_residual_J','electrical_balance_residual_J']:record[key]=summary[key]
            rows.append(record)
            if row['step_s']==p['primary_steps_s'][-1]:
                old=base['result']['summary'];actual=summary['dc_J'];proxy_fraction=summary['back_proxy_dc_bias_J']/actual if actual else 'NOT_APPLICABLE_ZERO_DC'
                contrasts.append({**{key:row[key] for key in ['case_id','conductance_W_m2K','front_capacity_fraction_exact','source_case_sha256','isothermal_source_row_sha256']},
                    'profile_id':case['profile_id'],'source_h_W_m2K':case['h_W_m2_K'],'source_C_J_m2K':case['C_A_J_m2_K'],'source_sky_offset_K':case['sky_offset_K'],
                    'source_isothermal_step_s':1.25,'corrected_two_node_step_s':row['step_s'],
                    'final_front_minus_isothermal_K':summary['final_front_K']-old['final_temperature_K'],
                    'final_back_minus_isothermal_K':summary['final_back_K']-old['final_temperature_K'],
                    'dc_minus_isothermal_J':actual-old['dc_J'],'net_export_minus_isothermal_J':summary['net_export_J']-old['net_export_J'],
                    'storage_minus_isothermal_J':summary['storage_J']-old['storage_J'],
                    'sampled_min_front_minus_back_K':summary['sampled_min_gap_K'],'sampled_max_front_minus_back_K':summary['sampled_max_gap_K'],
                    'rear_readout_dc_bias_J':summary['back_proxy_dc_bias_J'],'rear_readout_dc_bias_fraction':proxy_fraction,
                    'rear_readout_net_export_bias_J':summary['back_proxy_net_export_bias_J'],
                    'net_export_direction':direction(summary['net_export_J']-old['net_export_J'],p['display_energy_guard_J'])})
        tables={name:table(name,data) for name,data in [('two-node-pv-runs.csv',rows),('two-node-pv-contrasts.csv',contrasts)]}
        display=[]
        for K in p['conductance_W_m2K']:
            selected=[r for r in contrasts if r['conductance_W_m2K']==K];active=[r for r in selected if isinstance(r['rear_readout_dc_bias_fraction'],float)]
            display.append({'conductance_W_m2K':K,'cases':len(selected),'illuminated_cases':len(active),
                'net_export_directions':dict(Counter(r['net_export_direction'] for r in selected)),
                'min_net_export_minus_isothermal_Wh':min(r['net_export_minus_isothermal_J']/3600 for r in selected),
                'max_net_export_minus_isothermal_Wh':max(r['net_export_minus_isothermal_J']/3600 for r in selected),
                'max_rear_readout_dc_bias_fraction':max(r['rear_readout_dc_bias_fraction'] for r in active),
                'min_sampled_front_minus_back_K':min(r['sampled_min_front_minus_back_K'] for r in selected),
                'max_sampled_front_minus_back_K':max(r['sampled_max_front_minus_back_K'] for r in selected)})
        lineage=[]
        for stage in stages:
            result=load(stage/'results/study.json');audit=load(stage/'results/independent.json')
            lineage.append({'version':result['version'],'study_sha256':sha(stage/'results/study.json'),'audit_sha256':sha(stage/'results/independent.json'),
                            'status':result['status'],'primary_failed_refinements':sum(r['status']!='PASS' for r in result['refinement_checks']),
                            'independent_failed_cases':sum(r['status']!='PASS' for r in audit['independent_cases'])})
        write('two-node-pv-numerical-summary.json',{'status':'PASS','study_sha256':args.study_sha256,'independent_sha256':args.audit_sha256,
              'display_rows':display,'source_case_and_baseline_hashes_reopened':len(rows),'CSV_tables':tables,'lineage':lineage,
              'maximum_primary_refinement_temperature_difference_K':max(r['maximum_temperature_difference_K'] for r in report['refinement_checks']),
              'maximum_primary_refinement_energy_gross_normalized':max(r['maximum_energy_gross_normalized_difference'] for r in report['refinement_checks']),
              'maximum_independent_temperature_difference_K':max(r['maximum_temperature_difference_K'] for r in independent['independent_cases']),
              'maximum_independent_energy_gross_normalized':max(r['maximum_energy_gross_normalized_difference'] for r in independent['independent_cases']),
              'new_measurements':0,'physical_validation':False,'empirical_or_continuous_bounds':False,'annual_yield_estimate':None})
    assert before=={str(f.relative_to(OWNER)):(sha(f),str(f.stat().st_mtime_ns)) for stage in stages for f in stage.rglob('*') if f.is_file() and '__pycache__' not in f.parts}
    print('PASS',args.mode,flush=True)


if __name__=='__main__':main()
