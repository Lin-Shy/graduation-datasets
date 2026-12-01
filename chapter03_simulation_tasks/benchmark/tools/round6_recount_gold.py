"""Recount full-window, task-matched candidate Gold from authenticated raw evidence."""
from pathlib import Path
from datetime import datetime,timezone
import json,re,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.restart_lineage import input_identity,verify_operator_restart
from evaluator.output_validator import read_probe
from tools.restart_probes import read_restart_probe
OUT=ROOT/'references/review/round6';rows=[];checked={}
def proof(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)}
def verify(p,expected,errors,label):
    if not p.is_file():errors.append('missing:'+label);return
    key=str(p.resolve())
    if key not in checked:checked[key]=sha256(p)
    if checked[key]!=expected:errors.append('hash:'+label)
for tp in sorted((ROOT/'tasks').glob('*/task.yaml')):
    task=load(tp);tid=tp.parent.name;gp=ROOT/task['reference']['gold_manifest'];g=load(gp)
    row={'task_id':tid,'manifest_status':g['status'],'complete_task_matched_candidate':False,'gold_manifest_path':gp.relative_to(ROOT).as_posix(),'errors':[]};e=row['errors']
    if not g.get('case_directory'):
        row['reason']='No registered complete task-matched raw run; independent diagnostic or incomplete runs do not count.';rows.append(row);continue
    try:
        case=ROOT/g['case_directory'];bp=ROOT/g['candidate_input']['build_record']['path'];orig=load(bp)
        verify(bp,g['candidate_input']['build_record']['sha256'],e,'original_build')
        if input_identity(orig)!=g.get('input_identity_sha256'):e.append('input_identity')
        for f in orig['input_files']:verify(ROOT/g['input_directory']/f['path'],f['sha256'],e,'original_input:'+f['path'])
        rp=case.parent/(case.name+'-run.json');run=load(rp);cbp=case.parent/(case.name+'-build.json');build=load(cbp)
        verify(cbp,run['build_sha256'],e,'run_build')
        if build.get('restart'):
            parts=Path(build['restart']['original_case']).as_posix().split('/continuation-',1)[1].split('/')
            e.extend(verify_operator_restart(case,orig,ROOT/'references/runs'/parts[0]/parts[1]))
        elif input_identity(build)!=input_identity(orig):e.append('run_input_mismatch')
        # setFields/setRefinedFields legitimately rewrite 0/alpha.*. Verify the
        # immutable construction copy above, runtime dictionaries here, and all
        # initialized native 0/* against the run output receipt below.
        for f in build['input_files']:
            if not f['path'].startswith('0/'):verify(case/f['path'],f['sha256'],e,'run_input:'+f['path'])
        for f in run['output_files']:verify(case/f['path'],f['sha256'],e,'native_output:'+f['path'])
        for f in g['files']:verify(ROOT/f['path'],f['sha256'],e,'gold_binding:'+f['path'])
        if run.get('environment_file'):
            env=case.parent/run['environment_file'];verify(env,run['environment_sha256'],e,'environment')
        else:
            env=ROOT/g['environment']['path'];verify(env,g['environment']['sha256'],e,'legacy_group_environment')
        logs=case.parent/(case.name+'-logs')
        for cmd in run['commands']:verify(logs/Path(cmd['log']).name,cmd['sha256'],e,'command_log')
        log=(logs/'log.blastFoam').read_text(errors='replace');times=re.findall(r'^Time = (\S+)',log,re.M)
        target=orig['end_time_s']
        if not(run.get('solver_completed') and re.search(r'^End\s*$',log,re.M) and times and float(times[-1])>=target):e.append('incomplete_solver_window')
        if not run['commands'] or run['commands'][-1]['argv']!=['blastFoam'] or any(c['exit_code'] or c.get('timed_out') for c in run['commands']):e.append('failed_run_command')
        sensors=[]
        contract={'condition_id':orig['condition_id'],'coordinate_system':'right-handed Cartesian SI m','pressure_definition':'gauge_static'}
        for i,xyz in enumerate(orig['probes_m']):
            probe={'path':'postProcessing/probes/0/p','column_index':i,'position_m':xyz,'input_pressure_unit':'Pa',
                'input_pressure_definition':'absolute_static','baseline_pa':orig.get('baseline_pa',101298.),'sensor_id':'P'+str(i+1),
                'sampling_kind':orig.get('sampling_kind','point_static'),'normal':None,'coordinate_tolerance_m':1e-11 if orig.get('probe_function')=='patchProbes' else 0.}
            s=read_restart_probe(case,probe,contract,build['restart']) if build.get('restart') else read_probe(case,probe,contract)
            sensors.append({'sensor_id':probe['sensor_id'],'samples':len(s['time_s']),'window_s':[s['time_s'][0],s['time_s'][-1]]})
            if s['time_s'][0]!=0 or s['time_s'][-1]<target:e.append('sensor_window:'+probe['sensor_id'])
        row.update(complete_task_matched_candidate=not e,original_input_identity_sha256=input_identity(orig),
            original_build=proof(bp),run_receipt=proof(rp),run_completed_utc=run['completed_utc'],target_time_s=target,sensors=sensors,
            raw_file_count=len(run['output_files']),initialized_field_authentication='Original constructor inputs plus successful native initialization command log, followed by exact run-output hash of initialized 0/*; not an equality test between pre/post setFields.',
            environment_binding='per-run receipt' if run.get('environment_file') else 'legacy archived group environment and Gold binding; no invented per-run receipt',scientific_acceptance='not_determined',human_approval='pending')
    except (OSError,KeyError,ValueError,IndexError) as error:e.append('evidence_exception:'+str(error))
    rows.append(row)
ids=[r['task_id'] for r in rows if r['complete_task_matched_candidate']]
result={'captured_utc':datetime.now(timezone.utc).isoformat(),'method':'Actual raw SHA256, original input identity, run/log end time and every original native pressure window, recursively authenticated restart lineage; no count copied from manifest status.',
    'candidate_gold_count':len(ids),'total':len(rows),'candidate_gold_ids':ids,'not_complete_ids':[r['task_id'] for r in rows if r['task_id'] not in ids],
    'distinct_files_rehashed':len(checked),'rows':rows,'discrepancy_21_to_22':{'task_id':'B07-2','reason':'Late original 5ms restart completion after the earlier 21-candidate snapshot; not a shortened physical window or a new experimental reproduction.',
        'validated_by_this_recount':'B07-2' in ids},'note':'Full-window candidate count is independent of scientific validity and human approval; scientific readiness is computed separately from its objective checks.'}
dump(OUT/'gold-recount.json',result);print('verified candidate Gold',len(ids),'of',len(rows),'errors',[(r['task_id'],r['errors']) for r in rows if r['errors']])
