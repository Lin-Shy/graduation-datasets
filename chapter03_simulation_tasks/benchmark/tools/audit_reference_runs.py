"""Extract real reference-run evidence without declaring scientific acceptance."""
from __future__ import annotations
import argparse
import csv
import json
from pathlib import Path
import re
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.foam_fields import read_field
from evaluator.output_validator import read_probe
from evaluator.numerical_metrics import positive_impulse
from tools.restart_probes import read_restart_probe

LAYOUT={'byte_order':'little','scalar_bits':64,'label_bits':32}


def audit(case):
    case=case.resolve()
    run=load(case.parent/(case.name+'-run.json'));build=load(case.parent/(case.name+'-build.json'))
    errors=[]
    for r in run['output_files']:
        p=case/r['path']
        if not p.is_file() or sha256(p)!=r['sha256']:errors.append('output_hash:'+r['path'])
    logs=case.parent/(case.name+'-logs')
    if not run.get('solver_completed'):errors.append('solver_not_completed')
    mesh=(logs/'log.checkMesh').read_text(errors='replace') if (logs/'log.checkMesh').exists() else ''
    if 'Mesh OK.' not in mesh:errors.append('mesh_not_ok')
    text=(logs/'log.blastFoam').read_text(errors='replace') if (logs/'log.blastFoam').exists() else ''
    if re.search('FOAM FATAL|nan|segmentation',text,re.I):errors.append('solver_diagnostic')
    co=[float(x) for x in re.findall(r'Courant Number Mean/Max = \S+, (\S+)',text)]
    # This diagnoses the actual adaptive step; the design target remains 0.5.
    report={'case':case.name,'task_condition_id':build['condition_id'],'solver_completed':run.get('solver_completed'),
        'target_time_s':build['end_time_s'],'observed_time_s':run.get('last_log_time_s'),
        'mesh_ok':'Mesh OK.' in mesh,'maximum_logged_courant':max(co) if co else None,
        'fields':{},'sensors':[],'errors':errors,'scientific_acceptance':'pending',
        'human_review':{'status':'pending','reviewer':None},
        'sensitivity_review':{'status':'pending'},'repeatability':{'status':'pending'}}
    times=[]
    for p in case.iterdir():
        if p.is_dir():
            try:times.append((float(p.name),p))
            except ValueError:pass
    if not times:errors.append('missing_time_fields')
    else:
        t,folder=max(times)
        for field in ('p','rho','U','T'):
            try:
                f=read_field(folder/field,LAYOUT)
                report['fields'][field]={'count':f['count'],'minimum':min(f['internal']),
                    'maximum':max(f['internal']),'dimensions':f['dimensions'],'sha256':sha256(folder/field)}
                if field!='U' and min(f['internal'])<=0:errors.append('nonpositive_'+field)
            except (OSError,ValueError) as e:errors.append('field:'+field+':'+str(e))
    contract={'condition_id':build['condition_id'],'coordinate_system':'right-handed Cartesian SI m',
              'pressure_definition':'gauge_static'}
    probe_file=case/'postProcessing/probes/0/p'
    csv_path=case.parent/(case.name+'-pressure.csv')
    with csv_path.open('w',newline='',encoding='utf8') as f:
        writer=csv.writer(f);writer.writerow(['time_s','sensor_id','overpressure_pa'])
        for i,xyz in enumerate(build['probes_m']):
            probe={'path':'postProcessing/probes/0/p','column_index':i,'position_m':xyz,
                'input_pressure_unit':'Pa','input_pressure_definition':'absolute_static','baseline_pa':build.get('baseline_pa',101298.),
                'sensor_id':'P'+str(i+1),'sampling_kind':build.get('sampling_kind','point_static'),'normal':None,
                'coordinate_tolerance_m':1e-11 if build.get('probe_function')=='patchProbes' else 0.}
            try:
                s=(read_restart_probe(case,probe,contract,build['restart'])
                   if build.get('restart') else read_probe(case,probe,contract))
                if s['time_s'][-1]<build['end_time_s']:raise ValueError('probe_window_incomplete')
                start=s['time_s'][0];end=s['time_s'][-1]
                report['sensors'].append({'sensor_id':probe['sensor_id'],'position_m':xyz,
                    'samples':len(s['time_s']),'window_s':[start,end],
                    'peak_overpressure_pa':max(s['overpressure_pa']),
                    'positive_impulse_pa_s':positive_impulse(s['time_s'],s['overpressure_pa'],start,end)})
                writer.writerows(zip(s['time_s'],[probe['sensor_id']]*len(s['time_s']),s['overpressure_pa']))
            except (OSError,ValueError) as e:errors.append('probe:'+str(i)+':'+str(e))
    report['pressure_csv']={'path':csv_path.relative_to(ROOT).as_posix(),'sha256':sha256(csv_path)}
    report['engineering_checks_passed']=not errors
    dump(case.parent/(case.name+'-audit.json'),report)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args()
    for path in sorted(a.root.glob('*-run.json')):
        case=a.root/path.name.removesuffix('-run.json')
        r=audit(case);print(case.name,r['engineering_checks_passed'],r['errors'])
