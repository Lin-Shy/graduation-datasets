"""One ordered operator queue; active CFD children and old plans stay intact."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,signal,subprocess,sys
BASE=Path('/home/agent/principia/benchmark-build');stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
groups=['20261025-basic-r5-v3','20261025-thermo-r5','20261025-advanced-author-candidates','20261025-targeted-r5']
states={};jobs=[]
for group in groups:
    root=BASE/('continuation-'+group)
    prior=sorted(root.glob('redispatch-*.json'))
    dispatch=json.loads((prior[-1] if prior else root/'dispatch.json').read_text());pid=dispatch['pid']
    try:
        cmd=(Path('/proc')/str(pid)/'cmdline').read_bytes()
        if not any(str(root/name).encode() in cmd for name in ('round5_remote_queue.py','round5_queue_atomic.py')):raise RuntimeError('unexpected_dispatcher')
        os.kill(pid,signal.SIGTERM)
    except FileNotFoundError:pass
    state=json.loads((root/'queue-state.json').read_text());states[group]=state
    (root/('queue-state-before-combine-'+stamp+'.json')).write_text(json.dumps(state,indent=2)+'\n')
    for job in state['pending']:
        if not (root/(job['case']+'-run.json')).exists():jobs.append(job)
    if group!=groups[0]:
        (root/'queue-transferred.json').write_text(json.dumps({'utc':stamp,'pending_transferred_to':groups[0],
            'pending':state['pending'],'active_children_retained':state['active']},indent=2)+'\n')
priority=['B02-1-space','B02-1-first-step','A04-inspired-author-v1','A07-inspired-author-v1','A10-dual-sampling']
variants=['B04-1','B05-1','B08-1','B09-1','B02-2','B04-2','B05-2','B08-2','B09-2']
priority += [t+'-repeat' for t in variants]
priority += [t+'-'+check for t in variants[:4] for check in ('timehalf','boundary','space')]
priority += ['B10-1-timehalf']
rank={name:i for i,name in enumerate(priority)}
jobs.sort(key=lambda j:rank.get(j['case'],1000))
root=BASE/('continuation-'+groups[0]);plan=json.loads((root/'plan.json').read_text())
plan.update(jobs=jobs,maximum_total_cpu_jobs=5,maximum_wall_seconds=14400,
    kind='single_combined_operator_queue_no_agent',previous_states=states,
    physical_input_changes=False,priority_reason='Complete B02-1 numerical checks, run small source/mesh preflights, obtain real coverage of all10 priority Basic variants, then finish deeper checks; no Test task/model tuning.')
name='combined-plan-'+stamp+'.json';(root/name).write_text(json.dumps(plan,indent=2)+'\n')
with (root/('combined-queue-'+stamp+'.log')).open('xb') as log:
    proc=subprocess.Popen([sys.executable,str(root/'round5_queue_combined.py'),'--worker','--plan',name],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
(root/('redispatch-'+stamp+'.json')).write_text(json.dumps({'pid':proc.pid,'plan':name,'started_utc':datetime.now(timezone.utc).isoformat(),
    'queue_script_sha256':hashlib.sha256((root/'round5_queue_combined.py').read_bytes()).hexdigest(),
    'active_solver_children_stopped':False,'physical_input_changes':False},indent=2)+'\n')
print(json.dumps({'pid':proc.pid,'pending_jobs':len(jobs),'maximum_total_cpu_jobs':5}))
