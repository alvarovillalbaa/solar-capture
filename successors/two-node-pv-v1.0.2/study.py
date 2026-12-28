"""Exclusive two-node sensitivity capture and externally bound exact replay."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
import hashlib
import json
import math
import multiprocessing
from pathlib import Path
import model

HERE=Path(__file__).resolve().parent;OWNER=HERE.parents[1];PARENT=HERE.parent/'radiative-transient-pv-v1.0.1'
VERSION='en01/two-node-pv/1.0.2'
FILES=('README.md','reference.md','protocol.json','source-contract.json','source-review.json','development.json','deviation.json','upstream.py','model.py','reference.py','audit.py','study.py','tests/unit/test_two_node.py')
ENERGIES=tuple(name+'_J' for name in model.CHANNELS)+('storage_front_J','storage_back_J','storage_J','back_proxy_dc_bias_J','back_proxy_net_export_bias_J')


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def encoded(value):return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def digest(value):return hashlib.sha256(encoded(value)).hexdigest()
def load(path):
    def pairs(items):
        result={}
        for k,v in items:
            if k in result:raise ValueError('duplicate JSON key')
            result[k]=v
        return result
    return json.loads(path.read_bytes(),object_pairs_hook=pairs,parse_constant=lambda v:(_ for _ in ()).throw(ValueError(v)))
def exclusive(path,value):
    path.parent.mkdir(exist_ok=True)
    with path.open('xb') as f:f.write(encoded(value))
    return sha(path)
def sources():
    for name,meta in load(HERE/'source-contract.json')['files'].items():
        path=(OWNER/name).resolve()
        if Path(name).is_absolute() or '..' in Path(name).parts or not path.is_relative_to(OWNER):raise ValueError('unconfined source')
        if sha(path)!=meta['sha256'] or path.stat().st_size!=meta['bytes']:raise ValueError('source drift:'+name)
    p=load(HERE/'protocol.json');cases=load(PARENT/'matrix.json')['cases'];old=load(PARENT/'results/study.json');audit=load(PARENT/'results/independent.json')
    if p['version']!=VERSION or len(cases)!=32 or audit['status']!='PASS_INDEPENDENT_PV_HEAT_ENERGY_RECONSTRUCTION' or audit['first_result_sha256']!=sha(PARENT/'results/study.json') or audit['all_primary_numerical_gates_passed'] is not True:raise ValueError('producer admission differs')
    rows=[r for r in old['rows'] if r['arm']=='transient_radiative' and r['step_s']==1.25]
    if len(rows)!=32 or any(r['status']!='succeeded' for r in rows):raise ValueError('isothermal comparison matrix incomplete')
    index={r['case_id']:r for r in rows}
    if set(index)!={r['case_id'] for r in cases}:raise ValueError('source case linkage differs')
    for case in cases:
        expected={k:hashlib.sha256(json.dumps(case[k],sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest() for k in ['card','forcing']}
        if index[case['case_id']]['result']['input_sha256']!=expected:raise ValueError('source coefficients differ')
    return p,cases,index
def checked(freeze):
    if sha(HERE/'freeze.json')!=freeze:raise ValueError('external freeze differs')
    record=load(HERE/'freeze.json')
    if record['version']!=VERSION or set(record['files'])!=set(FILES):raise ValueError('freeze closure differs')
    for name,h in record['files'].items():
        if sha(HERE/name)!=h:raise ValueError('frozen source drift:'+name)
    return sources()
def schedule(p,cases,baseline):
    return [{'case':c,'conductance_W_m2K':K,'front_capacity_fraction_exact':p['front_capacity_fraction_exact'],
             'step_s':step,'source_case_sha256':digest(c),'isothermal_source_row_sha256':digest(baseline[c['case_id']])}
            for c in cases for K in p['conductance_W_m2K'] for step in p['primary_steps_s']]
def identity(task):return {k:task[k] for k in ['conductance_W_m2K','front_capacity_fraction_exact','step_s','source_case_sha256','isothermal_source_row_sha256']}|{'case_id':task['case']['case_id']}
def worker(task):
    row=identity(task)
    try:row.update(status='COMPLETED',result=model.simulate(task['case']['card'],task['case']['forcing'],task['conductance_W_m2K'],task['front_capacity_fraction_exact'],task['step_s']))
    except Exception as exc:row.update(status='RETAINED_ERROR',error=type(exc).__name__+':'+str(exc))
    return row
def mapped(function,tasks,workers):
    with ProcessPoolExecutor(max_workers=workers,mp_context=multiprocessing.get_context('spawn')) as executor:
        yield from executor.map(function,tasks,chunksize=1)
def balances(row,p):
    if row['status']!='COMPLETED':return {'status':'FAIL','retained_error':True}
    norms=[0.]*4;count=0
    for r in [row['result']['summary'],*row['result']['segments']]:
        scales=[max(1.,r['front_throughput_J'],abs(r['storage_front_J'])),max(1.,r['back_throughput_J'],abs(r['storage_back_J'])),
                max(1.,r['external_throughput_J'],abs(r['storage_front_J'])+abs(r['storage_back_J'])),max(1.,abs(r['dc_J']))]
        for j,(name,scale) in enumerate(zip(['front','back','global','electrical'],scales)):
            norms[j]=max(norms[j],abs(r[name+'_balance_residual_J'])/scale)
        count+=1
    return {'status':'PASS' if max(norms)<=p['balance_gross_normalized_tolerance'] else 'FAIL',
            'ledger_records':count,'maximum_front_back_global_electrical_normalized_residuals':norms}
def refinements(rows,p):
    index={(r['case_id'],r['conductance_W_m2K'],r['step_s']):r for r in rows};checks=[]
    for row in rows:
        if row['step_s']==p['primary_steps_s'][-1]:continue
        fine=index[row['case_id'],row['conductance_W_m2K'],p['primary_steps_s'][-1]]
        check={k:row[k] for k in ['case_id','conductance_W_m2K','step_s']}
        if row['status']!='COMPLETED' or fine['status']!='COMPLETED':check.update(status='FAIL',missing_pair=True)
        else:
            a,b=row['result']['summary'],fine['result']['summary'];scale=max(1.,b['external_throughput_J'],abs(b['storage_front_J'])+abs(b['storage_back_J']))
            temp=max(abs(a[name]-b[name]) for name in model.TEMPERATURES)
            energy=max(abs(a[name]-b[name])/scale for name in ENERGIES)
            check.update(status='PASS' if temp<=p['refinement_temperature_K'] and energy<=p['refinement_energy_gross_normalized'] else 'FAIL',maximum_temperature_difference_K=temp,maximum_energy_gross_normalized_difference=energy)
        checks.append(check)
    return checks
def capture(freeze):
    p,cases,base=checked(freeze);tasks=schedule(p,cases,base)
    if len(tasks)!=288:raise ValueError('registered run matrix differs')
    rows=[]
    for i,row in enumerate(mapped(worker,tasks,p['compute_workers'])):
        rows.append(row)
        if (i+1)%12==0:print(json.dumps({'completed_slots':i+1,'scheduled':len(tasks)}),flush=True)
    balance=[balances(row,p) for row in rows];refine=refinements(rows,p);checked(freeze)
    passed=all(r['status']=='COMPLETED' for r in rows) and all(r['status']=='PASS' for r in balance+refine)
    return {'version':VERSION,'freeze_sha256':freeze,'source_contract_sha256':sha(HERE/'source-contract.json'),
            'status':'PASS' if passed else 'RETAINED_NUMERICAL_FAILURE','rows':rows,'balance_checks':balance,'refinement_checks':refine,
            'isothermal_comparators_inherited_not_recomputed':32,'new_measurements':0,'physical_validation':False,
            'calibrated_cell_back_mapping':False,'annual_yield_or_operating_authority':False,'back_proxy_changes_thermal_extraction':False}
def audit(freeze,study_sha):
    import audit as checker
    p,cases,base=checked(freeze)
    if sha(HERE/'results/study.json')!=study_sha:raise ValueError('external first result differs')
    result=checker.check(load(HERE/'results/study.json'),p,cases,base);checked(freeze)
    return {'version':VERSION,'freeze_sha256':freeze,'study_sha256':study_sha,**result}
def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['seal','capture','audit','replay','audit-replay'])
    for name in ['freeze','study','audit']:parser.add_argument('--'+name+'-sha256')
    args=parser.parse_args()
    if args.action=='seal':
        if (HERE/'results').exists():raise ValueError('first outcome already exists')
        sources();print(exclusive(HERE/'freeze.json',{'version':VERSION,'files':{n:sha(HERE/n) for n in FILES}}));return
    p,*_=checked(args.freeze_sha256);is_audit=args.action in ['audit','audit-replay'];replay=args.action in ['replay','audit-replay'];path=HERE/'results'/('independent.json' if is_audit else 'study.json')
    if not replay:exclusive(HERE/'results'/('first-audit-attempt.json' if is_audit else 'first-capture-attempt.json'),{'action':args.action,'freeze_sha256':args.freeze_sha256,'study_sha256':args.study_sha256})
    result=audit(args.freeze_sha256,args.study_sha256) if is_audit else capture(args.freeze_sha256);raw=encoded(result)
    if replay:
        if sha(path)!=(args.audit_sha256 if is_audit else args.study_sha256) or path.read_bytes()!=raw:raise ValueError('exact-byte replay differs')
    else:exclusive(path,result)
    print(json.dumps({'status':result['status'],'sha256':sha(path),'bytes':len(raw)}),flush=True)
    if len(raw)>p['maximum_report_bytes']:raise ValueError('report budget exceeded;first bytes retained')
    if result['status']!='PASS':raise SystemExit(1)


if __name__=='__main__':main()


