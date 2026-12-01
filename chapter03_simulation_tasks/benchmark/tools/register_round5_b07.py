"""Register only a complete, authenticated original B07-2 5ms candidate."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.restart_lineage import verify_operator_restart
from tools.check_wedge_physics import inspect
def proof(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)}
def register():
    task='B07-2';root=ROOT/'references/runs/20261025-b07-r5-2';case=root/task
    p=root/(task+'-run.json')
    if not p.exists() or not load(p).get('solver_completed'):return {'registered':False,'reason':'original_5ms_window_not_complete_or_not_synchronized'}
    tpath=ROOT/f'tasks/{task}/task.yaml';t=load(tpath);gpath=ROOT/t['reference']['gold_manifest'];g=load(gpath)
    bp=ROOT/g['candidate_input']['build_record']['path'];original=load(bp)
    errors=verify_operator_restart(case,original,ROOT/'references/runs/20261022-b07-round3-2'/task)
    audit=load(root/(task+'-audit.json'));receipt=load(p)
    if receipt['build_sha256']!=sha256(root/(task+'-build.json')):errors.append('current_build_receipt_hash')
    if not audit.get('engineering_checks_passed'):errors+=audit['errors']
    if len(audit['sensors'])!=len(original['probes_m']) or any(s['window_s'][0]!=0 or s['window_s'][-1]<.005 for s in audit['sensors']):errors.append('incomplete_all_sensor_window')
    lineage=ROOT/'references/review/round5/B07-2-restart-lineage.json'
    dump(lineage,{'passed':not errors,'errors':errors,'original_physical_identity':original['input_identity_sha256'],
        'original_build':proof(bp),'resumed_build':proof(root/(task+'-build.json')),
        'previous_case':'references/runs/20261022-b07-round3-2/B07-2','construction_only_not_agent_restart_protocol':True})
    if errors:return {'registered':False,'errors':errors}
    env=root/receipt['environment_file']
    if sha256(env)!=receipt['environment_sha256']:raise ValueError('environment_hash')
    old_run=g.get('construction_run')
    if old_run and old_run.get('audit',{}).get('path')!=(root/(task+'-audit.json')).relative_to(ROOT).as_posix():
        g.setdefault('previous_construction_runs',[]).append(old_run)
    files=[{'path':(case/f['path']).relative_to(ROOT).as_posix(),'sha256':f['sha256']} for f in receipt['output_files']]
    files += [proof(path) for path in [p,root/(task+'-build.json'),root/(task+'-audit.json'),env,root/(task+'-pressure.csv'),lineage,*sorted((root/(task+'-logs')).glob('log.*'))]]
    g.update(status='gold_generated',case_directory=case.relative_to(ROOT).as_posix(),
        input_directory=bp.with_name(task).relative_to(ROOT).as_posix(),
        input_identity_sha256=original['input_identity_sha256'],files=files,
        construction_run={'audit':proof(root/(task+'-audit.json')),'complete':True,'input_identity_sha256':original['input_identity_sha256'],
            'source_build_sha256':sha256(bp),'csv':proof(root/(task+'-pressure.csv'))},
        restart_lineage=proof(lineage),environment=proof(env),
        run_evidence={**proof(p),'construction_only':True,'all_required_sensors_complete':True})
    g['series']=[{'sensor_id':'P'+str(i+1),'position_m':pos,'sampling_kind':'point_static','normal':None,
        'condition_id':g['condition_id'],'coordinate_system':'right-handed Cartesian SI m','pressure_definition':'gauge_static',
        'time_unit':'s','pressure_unit':'Pa','path':(root/(task+'-pressure.csv')).relative_to(ROOT).as_posix()} for i,pos in enumerate(original['probes_m'])]
    wp=ROOT/'references/review/round5/B07-2-wedge-physics.json';inspect(case,output_path=wp);g['physics_diagnostics']=proof(wp)
    t['reference']['gold_status']='gold_generated'
    t['construction_progress'].update(reference_run_complete=True,gold_generated=True,
        observed_run_progress={'captured_utc':receipt['completed_utc'],'last_observed_time_s':receipt['last_log_time_s'],
            'target_time_s':.005,'budget_wall_s':receipt['budget_wall_seconds'],'run_ended':True,'solver_completed':True})
    dump(gpath,g);dump(tpath,t)
    return {'registered':True,'task_id':task,'full_window_s':[0,.005],'sensors':len(g['series']),'scientific_approval':'pending'}
if __name__=='__main__':print(register())
