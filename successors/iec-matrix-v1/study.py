"""Source-conditioned20module matrix qualification;not annual PV validation."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import time
import record
import model


def run(protocol,inputs,pin):
    began=time.monotonic();modules=[]
    for spec in inputs['modules']:
        modules.append(model.build(spec,inputs))
        if time.monotonic()-began>protocol['phase_wall_seconds']:raise ValueError('phase wall cap')
    points=[r for m in modules for r in m['points']];contrasts=[r for m in modules for r in m['contrasts']];grid=[r for m in modules for r in m['grid']]
    by_irradiance=[]
    for g in map(Q,inputs['irradiances_W_m2']):
        selected=[r for r in points if r['irradiance_W_m2']==g and r['status']=='SCORED']
        by_irradiance.append({'irradiance_W_m2':g,'role':'CALIBRATION' if g==1000 else 'QUALIFICATION','summary':model.scores(selected)})
    return {'version':record.VERSION,'status':'PASS','freeze_sha256':pin,'source_binding_sha256':record.sha(record.HERE/'source-binding.json'),
        'acquisition_sha256':record.sha(record.HERE/'acquisition.json'),'Git_tree_chain':record.trees(),'modules':modules,'by_irradiance':by_irradiance,
        'counts':{'source_module_labels':len(modules),'published_rows':len(points),'source_numeric_cells':len(points)*8,'calibration_rows':sum(r['role']=='CALIBRATION' for r in points),
            'qualification_rows':sum(r['role']=='QUALIFICATION' for r in points),'point_statuses':dict(Counter(r['status'] for r in points)),
            'grid_slots':len(grid),'grid_statuses':dict(Counter(r['status'] for r in grid)),'contrast_slots':len(contrasts),'contrast_statuses':dict(Counter(r['status'] for r in contrasts))},
        'new_measurements':0,'physical_validation':False,'physical_uncertainty_bounds':False,'independent_lab_or_specimen_authentication':False,
        'untouched_empirical_holdout':False,'metadata_fit_parameters_imported':False,'thermal_or_optical_parameters_identified':False,
        'annual_energy_or_material_superiority':False,'native_API_admission':False,'operating_authority':'none'}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['capture','replay']);p.add_argument('--freeze-sha256',required=True);p.add_argument('--study-sha256');a=p.parse_args();protocol=record.checked(a.freeze_sha256);path=record.HERE/'results/study.json'
    if a.mode=='capture' and path.exists():raise ValueError('preserve first capture')
    if a.mode=='replay' and record.sha(path)!=a.study_sha256:raise ValueError('external study pin')
    obj=run(protocol,record.load(record.HERE/'inputs.json'),a.freeze_sha256)
    if a.mode=='capture':record.write(path,obj)
    elif path.read_bytes()!=record.encoded(obj):raise ValueError('exact study replay')
    print({'status':'PASS','mode':a.mode,'sha256':record.sha(path),'counts':obj['counts']})
