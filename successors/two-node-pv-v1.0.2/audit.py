"""Independent channel arithmetic and Heun control; preserve primary failures."""
from decimal import Decimal,localcontext
from fractions import Fraction
import json
import math
import model
import reference


def decimal_balance(r):
    with localcontext() as context:
        context.prec=50;d=lambda name:Decimal.from_float(float(r[name]))
        front=d('absorbed_J')-d('dc_J')-d('convection_front_J')-d('radiation_front_out_J')+d('radiation_front_in_J')-d('transfer_J')-d('storage_front_J')
        back=d('transfer_J')-d('convection_back_J')-d('radiation_back_out_J')+d('radiation_back_in_J')-d('storage_back_J')
        global_=d('absorbed_J')-d('dc_J')-d('convection_front_J')-d('convection_back_J')-d('radiation_front_out_J')+d('radiation_front_in_J')-d('radiation_back_out_J')+d('radiation_back_in_J')-d('storage_J')
        electric=d('dc_J')-d('wiring_loss_J')-d('inverter_loss_J')-d('clipping_J')-d('export_J')
        scales=[max(1.,r['front_throughput_J'],abs(r['storage_front_J'])),max(1.,r['back_throughput_J'],abs(r['storage_back_J'])),
                max(1.,r['external_throughput_J'],abs(r['storage_front_J'])+abs(r['storage_back_J'])),max(1.,abs(r['dc_J']))]
        return [float(abs(x)/Decimal.from_float(scale)) for x,scale in zip([front,back,global_,electric],scales)]


def compare(task):
    row,p,case=task;ref=reference.simulate(case['card'],case['forcing'],row['conductance_W_m2K'],p['front_capacity_fraction_exact'],p['independent_step_s'])
    result=row['result'];temps=[];energies=[];scalars=0
    for a,b in [(result['summary'],ref['summary']),*zip(result['segments'],ref['segments'])]:
        fields=model.TEMPERATURES if a is result['summary'] else ('end_front_K','end_back_K')
        temps.extend(abs(a[name]-b[name]) for name in fields)
        scale=max(1.,b['external_throughput_J'],abs(b['storage_front_J'])+abs(b['storage_back_J']))
        energies.extend(abs(a[name]-b[name])/scale for name in [*(n+'_J' for n in reference.NAMES),'storage_front_J','storage_back_J','storage_J'])
        scalars+=len(fields)+len(reference.NAMES)+3
    temperature=max(temps);energy=max(energies)
    return {'case_id':row['case_id'],'conductance_W_m2K':row['conductance_W_m2K'],
            'status':'PASS' if temperature<=p['independent_temperature_K'] and energy<=p['independent_energy_gross_normalized'] else 'FAIL',
            'maximum_temperature_difference_K':temperature,'maximum_energy_gross_normalized_difference':energy,
            'scalar_comparisons':scalars,'reference_project_model_imported':False}


def worker(task):
    try:return compare(task)
    except Exception as exc:
        row=task[0]
        return {'case_id':row['case_id'],'conductance_W_m2K':row['conductance_W_m2K'],
                'status':'RETAINED_ERROR','error':type(exc).__name__+':'+str(exc),'scalar_comparisons':0}


def check(report,p,cases,baseline):
    import study
    if report['version']!=p['version'] or report['freeze_sha256']!=study.sha(study.HERE/'freeze.json') or report['source_contract_sha256']!=study.sha(study.HERE/'source-contract.json') or report['new_measurements']!=0 or report['isothermal_comparators_inherited_not_recomputed']!=32:raise ValueError('study source or claim header differs')
    if report['physical_validation'] is not False or report['calibrated_cell_back_mapping'] is not False or report['back_proxy_changes_thermal_extraction'] is not False or report['annual_yield_or_operating_authority'] is not False:raise ValueError('physical or proxy promotion')
    expected=study.schedule(p,cases,baseline)
    if len(report['rows'])!=len(expected):raise ValueError('run matrix incomplete')
    for row,task in zip(report['rows'],expected):
        if {k:row[k] for k in study.identity(task)}!=study.identity(task):raise ValueError('source coefficients,case or baseline binding differs')
    balance=[study.balances(row,p) for row in report['rows']];refine=study.refinements(report['rows'],p)
    if report['balance_checks']!=balance or report['refinement_checks']!=refine:raise ValueError('primary numerical gate records differ')
    reconstructed=0;maximum=0.;capacity_checks=0;storage_checks=0
    lookup={c['case_id']:c for c in cases};fine=[]
    for row in report['rows']:
        if row['status']!='COMPLETED':continue
        result=row['result'];case=lookup[row['case_id']];C=case['card']['heat_capacity_J_m2K'];fraction=float(Fraction(p['front_capacity_fraction_exact']))
        if result['front_capacity_J_m2K']!=C*fraction or result['back_capacity_J_m2K']!=C-C*fraction or result['back_proxy_is_readout_only'] is not True or result['sampled_extrema_are_continuous_bounds'] is not False:raise ValueError('capacity,readout or extrema interpretation differs')
        capacity_checks+=1
        for r in [result['summary'],*result['segments']]:
            values=decimal_balance(r);maximum=max(maximum,*values);reconstructed+=4
        with localcontext() as context:
            context.prec=50;D=lambda x:Decimal.from_float(float(x));area=D(case['card']['aperture_m2']);initial=case['forcing']['initial_temperature_K']
            for r in [result['summary'],*result['segments']]:
                for node in ['front','back']:
                    start=r.get('start_'+node+'_K',initial);end=r.get('end_'+node+'_K',r.get('final_'+node+'_K'))
                    expected=area*D(result[node+'_capacity_J_m2K'])*(D(end)-D(start));actual=D(r['storage_'+node+'_J'])
                    if abs(actual-expected)>Decimal('1e-12')*max(Decimal(1),abs(expected)):raise ValueError('node storage is inconsistent with capacity and temperatures')
                    storage_checks+=1
        if row['step_s']==p['primary_steps_s'][-1]:fine.append((row,p,case))
    independent=[]
    for i,result in enumerate(study.mapped(worker,fine,p['compute_workers'])):
        independent.append(result)
        if (i+1)%12==0:print(json.dumps({'independent_cases':i+1,'scheduled':len(fine)}),flush=True)
    primary_pass=all(r['status']=='PASS' for r in balance+refine) and all(r['status']=='COMPLETED' for r in report['rows'])
    if report['status']!=('PASS' if primary_pass else 'RETAINED_NUMERICAL_FAILURE'):raise ValueError('primary gate status was promoted or changed')
    independent_pass=len(fine)==96 and all(r['status']=='PASS' for r in independent) and maximum<=p['balance_gross_normalized_tolerance']
    return {'status':'PASS' if primary_pass and independent_pass else 'RETAINED_NUMERICAL_FAILURE',
            'primary_all_numerical_gates_passed':primary_pass,'independent_all_controls_passed':independent_pass,
            'independent_logical_cases':len(independent),'independent_scalar_comparisons':sum(r['scalar_comparisons'] for r in independent),
            'Decimal_balance_predicates':reconstructed,'capacity_and_proxy_interpretation_checks':capacity_checks,
            'independent_node_storage_predicates':storage_checks,
            'maximum_Decimal_normalized_balance_residual':maximum,'independent_cases':independent,
            'independent_reference_imports_primary_physics':False,'shared_governing_equations':True,
            'formal_proof_checker':False,'physical_validation':False}


