"""Remote-only scheduler edit: retain active children and all old plans."""
from pathlib import Path
from datetime import datetime,timezone
import json,os,signal,subprocess,sys
base=Path('/home/agent/principia/benchmark-build');stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
root=base/'continuation-20261025-basic-r5-v3';thermo=base/'continuation-20261025-thermo-r5-v2'
states=[]
for folder,dispatch in ((root,sorted(root.glob('redispatch-*.json'))[-1]),(thermo,thermo/'dispatch.json')):
    record=json.loads(dispatch.read_text());pid=record['pid']
    try:
        args=(Path('/proc')/str(pid)/'cmdline').read_bytes()
        if not any(str(folder/s).encode() in args for s in ('round5_queue_combined.py','round5_remote_queue.py')):raise RuntimeError('unexpected_dispatcher')
        os.kill(pid,signal.SIGTERM)
    except FileNotFoundError:pass
    state=json.loads((folder/'queue-state.json').read_text());states.append(state)
    (folder/('queue-state-before-final-priority-'+stamp+'.json')).write_text(json.dumps(state,indent=2)+'\n')
jobs=[]
for folder,state in zip((root,thermo),states):
    for job in state['pending']:
        group=job.get('group',folder.name.removeprefix('continuation-'));target=base/('continuation-'+group)
        if not (target/(job['case']+'-run.json')).exists():jobs.append({**job,'group':group})
priority=['B02-1-early-transient','B10-1-timehalf']
first=['B04-1','B05-1','B08-1','B09-1']
# Complete all four applicable checks on each first variant before the second
# variant's deeper checks; second variants are still explicit queued work.
priority += [t+'-'+c for t in first for c in ('repeat','timehalf','boundary','space')]
rank={n:i for i,n in enumerate(priority)};jobs.sort(key=lambda j:rank.get(j['case'],1000))
plan=json.loads((root/states[0]['plan_file']).read_text())
plan.update(jobs=jobs,maximum_wall_seconds=14400,maximum_total_cpu_jobs=5,
    previous_queue_states=states,active_solver_children_retained=True,physical_input_changes=False,
    reason='Run the short early-thermo localization and targeted B10 control, then complete all applicable checks of first B04/B05/B08/B09 variants before second variants. No model, threshold, task or split tuning.')
name='final-priority-plan-'+stamp+'.json';(root/name).write_text(json.dumps(plan,indent=2)+'\n')
with (root/('final-priority-queue-'+stamp+'.log')).open('xb') as log:
    proc=subprocess.Popen([sys.executable,str(root/'round5_queue_combined.py'),'--worker','--plan',name],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
record={'started_utc':datetime.now(timezone.utc).isoformat(),'pid':proc.pid,'plan':name,'previous_active_jobs_retained':states[0]['active'],'physical_input_changes':False}
(root/('redispatch-'+stamp+'.json')).write_text(json.dumps(record,indent=2)+'\n')
(thermo/'queue-transferred.json').write_text(json.dumps({'utc':stamp,'target':str(root),'pending_transferred':states[1]['pending'],'active_children_retained':states[1]['active']},indent=2)+'\n')
print(json.dumps({'pending':len(jobs),'pid':proc.pid,'maximum_global_jobs':5}))
