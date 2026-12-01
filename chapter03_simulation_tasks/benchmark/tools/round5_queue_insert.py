"""Remote queue-only insertion, with retained active children and prior plans."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,json,os,re,signal,subprocess,sys
p=argparse.ArgumentParser();p.add_argument('--group',required=True);p.add_argument('--case');p.add_argument('--seconds',type=int);a=p.parse_args()
if not re.fullmatch(r'20261025-[a-z0-9-]+',a.group):raise SystemExit('unsafe_group')
base=Path('/home/agent/principia/benchmark-build');root=base/'continuation-20261025-basic-r5-v3';target=base/('continuation-'+a.group)
extra=[{'group':a.group,'case':a.case,'wall_seconds':a.seconds}] if a.case else json.loads((target/'plan.json').read_text())['jobs']
for job in extra:
    name=job['case'];seconds=job['wall_seconds']
    if job.get('group')!=a.group or not re.fullmatch(r'[AB][0-9]{2}[a-zA-Z0-9-]*',name) or not isinstance(seconds,int) or not 1<=seconds<=14400:raise SystemExit('unsafe_job')
    if (target/(name+'-run.json')).exists():raise SystemExit('existing_run_refused')
    if not (target/(name+'-build.json')).is_file():raise SystemExit('job_not_prepared')
dispatch=json.loads(sorted(root.glob('redispatch-*.json'))[-1].read_text());pid=dispatch['pid']
args=(Path('/proc')/str(pid)/'cmdline').read_bytes()
if str(root/'round5_queue_combined.py').encode() not in args:raise RuntimeError('unexpected_dispatcher')
os.kill(pid,signal.SIGTERM)
state=json.loads((root/'queue-state.json').read_text());plan=json.loads((root/state['plan_file']).read_text())
stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
(root/('queue-state-before-insertion-'+stamp+'.json')).write_text(json.dumps(state,indent=2)+'\n')
jobs=extra+state['pending']
if len({(j.get('group'),j['case']) for j in jobs})!=len(jobs):raise RuntimeError('duplicate_job')
plan.update(jobs=jobs,maximum_wall_seconds=14400,previous_active_jobs_retained=state['active'],physical_input_changes=False,
    inserted_job_reason='Corrected short diagnostic in a new immutable group; earlier failure retained. Existing active CFD children remain running.')
name='inserted-plan-'+stamp+'.json';(root/name).write_text(json.dumps(plan,indent=2)+'\n')
with (root/('inserted-queue-'+stamp+'.log')).open('xb') as log:
    proc=subprocess.Popen([sys.executable,str(root/'round5_queue_combined.py'),'--worker','--plan',name],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
(root/('redispatch-'+stamp+'.json')).write_text(json.dumps({'pid':proc.pid,'plan':name,'started_utc':datetime.now(timezone.utc).isoformat(),'physical_input_changes':False,'active_children_retained':state['active']},indent=2)+'\n')
print(json.dumps({'new_pending':len(jobs),'pid':proc.pid,'inserted_cases':[j['case'] for j in extra]}))
