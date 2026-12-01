"""Compare actual repeats/refinements without post-hoc pass tolerances."""
from pathlib import Path
import csv
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.numerical_metrics import interpolate,nmse,nrmse_percent,positive_impulse
from evaluator.experimental_metrics import ape_percent
from tools.update_construction_progress import identity
from tools.check_reference_physics import inspect


def pressure(path):
    with path.open(newline='',encoding='utf8') as f:rows=list(csv.DictReader(f))
    return {sid:([float(r['time_s']) for r in rows if r['sensor_id']==sid],
                 [float(r['overpressure_pa']) for r in rows if r['sensor_id']==sid])
            for sid in {r['sensor_id'] for r in rows}}


def compare(group,name,other_group,other_name,kind):
    first=ROOT/'references/runs'/group/name;second=ROOT/'references/runs'/other_group/other_name
    a=first.parent/(name+'-audit.json');b=second.parent/(other_name+'-audit.json')
    if not a.exists() or not b.exists():return None
    aa=load(a);bb=load(b)
    if not aa['engineering_checks_passed'] or not bb['engineering_checks_passed']:return None
    ab=load(first.parent/(name+'-build.json'));bc=load(second.parent/(other_name+'-build.json'))
    result={'kind':kind,'reference_case':first.relative_to(ROOT).as_posix(),'comparison_case':second.relative_to(ROOT).as_posix(),
        'same_input_files':identity(ab)==identity(bc),'full_target_time_s':ab['end_time_s'],
        'files':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)} for p in (a,b)],'sensors':{},
        'formal_pressure_threshold_applied':False,'human_review':'pending'}
    if ab['end_time_s']!=bc['end_time_s'] or ab['probes_m']!=bc['probes_m']:raise ValueError('unmatched_physical_observation_contract')
    if kind=='identical_input_repeat' and not result['same_input_files']:raise ValueError('repeat_has_different_inputs')
    pa=inspect(first);pb=inspect(second)
    va=pa.get('source_resolution',{}).get('actual_initial_C4_volume_m3')
    vb=pb.get('source_resolution',{}).get('actual_initial_C4_volume_m3')
    result['source_volumes_m3']=[va,vb]
    result['source_volume_difference_fraction']=(vb-va)/va if va else None
    result['interpretation']=('Identical input repeat, no formal scientific approval.' if kind=='identical_input_repeat' else
        'Grid comparison is confounded by a changed discrete charge volume; cannot claim convergence.'
        if va and vb and abs(vb-va)>va*1e-10 else
        'Nominal source volume is conserved; pressure differences still require scientific assessment and spatial/time/domain sensitivity.')
    ref_csv=first.parent/(name+'-pressure.csv');other_csv=second.parent/(other_name+'-pressure.csv')
    result['pressure_csv_bitwise_equal']=sha256(ref_csv)==sha256(other_csv)
    ra=pressure(ref_csv);rb=pressure(other_csv)
    for sid,(times,values) in ra.items():
        pt,pv=rb[sid]
        if times[0]!=pt[0] or times[-1]!=pt[-1] or times[-1]<ab['end_time_s']:raise ValueError('incomplete_comparison_window')
        pred=interpolate(pt,pv,times);scale=max(abs(x) for x in values)
        try:
            reference_impulse=positive_impulse(times,values,times[0],times[-1])
            comparison_impulse=positive_impulse(pt,pv,pt[0],pt[-1])
            result['sensors'][sid]={'nmse':nmse(values,pred,minimum_energy=0.),
                'nrmse_percent_reference_max_abs_scale':nrmse_percent(values,pred,scale=scale),
                'peak_ape_percent':ape_percent(max(values),max(pv),resolution=0.),
                'reference_positive_impulse_pa_s':reference_impulse,
                'comparison_positive_impulse_pa_s':comparison_impulse,
                'window_positive_impulse_ape_percent':ape_percent(reference_impulse,comparison_impulse,resolution=0.),
                'window_s':[times[0],times[-1]]}
        except ValueError as e:result['sensors'][sid]={'status':'not_evaluable','reason':str(e)}
    if kind=='identical_input_repeat':result['software_reproducibility']='passed' if result['same_input_files'] and result['pressure_csv_bitwise_equal'] else 'differences_observed'
    out=second.parent/(other_name+'-comparison.json');dump(out,result);return result


if __name__=='__main__':
    for a,b,c,d,kind in [('20261022-conservative','A10-fine','20261022-a10-finer','A10-finer','spatial_refinement'),
                         ('20261022-conservative','A10-fine','20261022-a10-finer-v2','A10-finer','spatial_refinement'),
                         ('20261022-conservative','A10','20261022-a10-time','A10-time-half','temporal_refinement')]:
        r=compare(a,b,c,d,kind)
        if r:print(d,r['interpretation'])
    r=compare('20261022-freefield','B01-1','20261022-freefield','B01-1-fine','spatial_refinement')
    if not r:r=compare('20261022-freefield','B01-1','20261022-freefield-recovery','B01-1-fine','spatial_refinement')
    if r:print('B01-1',r['interpretation'])
    r=compare('20261022-conservative','A01','20261022-a01-recovery','A01-fine','spatial_refinement')
    if r:print('A01 resumed fine',r['interpretation'])
    for tid in ('A10','A01'):
        for group,other in [('20261022-v1','20261022-checks'),('20261022-conservative','20261022-conservative')]:
            for suffix,kind in [('-repeat','identical_input_repeat'),('-fine','spatial_refinement')]:
                r=compare(group,tid,other,tid+suffix,kind)
                if r:print(tid,group,kind,r.get('software_reproducibility',r['interpretation']))
