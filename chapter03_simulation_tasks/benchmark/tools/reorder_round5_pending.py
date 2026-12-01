"""Preserve dispatch history, keep active solver children, reorder unstarted jobs."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,json,os,signal,subprocess,sys,time
BASE=Path('/home/agent/principia/benchmark-build')
p=argparse.ArgumentParser();p.add_argument('--group',required=True,choices=['20261025-basic-r5-v3','20261025-targeted-r5','20261025-advanced-author-candidates']);a=p.parse_args()
root=BASE/('continuation-'+a.group);stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
dispatch=json.loads((root/'dispatch.json').read_text());pid=dispatch['pid']
try:
    cmd=(Path('/proc')/str(pid)/'cmdline').read_bytes()
    if str(root/'round5_remote_queue.py').encode() not in cmd:raise RuntimeError('unexpected_queue_process')
    os.kill(pid,signal.SIGTERM)
except FileNotFoundError:pass
state=json.loads((root/'queue-state.json').read_text());pending=state['pending']
(root/('queue-state-before-'+stamp+'.json')).write_text(json.dumps(state,indent=2)+'\n')
plan=json.loads((root/'plan.json').read_text());old=plan.copy()
if a.group=='20261025-basic-r5-v3':
    first=['B02-1-space']
    tasks=['B04-1','B05-1','B08-1','B09-1','B02-2','B04-2','B05-2','B08-2','B09-2']
    preferred=first+[t+'-repeat' for t in tasks]
    preferred += [t+'-'+c for t in tasks[:4] for c in ('timehalf','boundary','space')]
    rank={n:i for i,n in enumerate(preferred)}
    pending.sort(key=lambda j:rank.get(j['case'],1000+plan['jobs'].index(j)))
plan.update(jobs=pending,maximum_wall_seconds=14400,
    original_plan_sha256=__import__('hashlib').sha256((root/'plan.json').read_bytes()).hexdigest(),
    previous_active_jobs_retained=state['active'],reason='Prioritize full B02-1 checks and actual coverage of every priority Basic variant; atomic cross-queue reservations; physical inputs unchanged.')
name='resume-plan-'+stamp+'.json';(root/name).write_text(json.dumps(plan,indent=2)+'\n')
script=root/'round5_queue_atomic.py'
with (root/('queue-'+stamp+'.log')).open('xb') as log:
    proc=subprocess.Popen([sys.executable,str(script),'--worker','--plan',name],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
(root/('redispatch-'+stamp+'.json')).write_text(json.dumps({'pid':proc.pid,'plan':name,'old_dispatch':dispatch,
    'started_utc':datetime.now(timezone.utc).isoformat(),'active_children_stopped':False,'physical_inputs_changed':False},indent=2)+'\n')
print(json.dumps({'group':a.group,'pid':proc.pid,'pending':len(pending),'active_previous':len(state['active'])}))
