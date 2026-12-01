"""Timestamped live observations; an active receipt is never a completion."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,json,shlex,subprocess,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,load,sha256
p=argparse.ArgumentParser();p.add_argument('--sync-ended',action='store_true');a=p.parse_args()
code='''from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,shutil,subprocess
b=Path('/home/agent/principia/benchmark-build');rows=[];queues={};metadata=[];fixtures=[]
for root in sorted([p for p in b.glob('continuation-2026*') if p.name.startswith(('continuation-20261025-','continuation-20261027-'))]):
 if not root.is_dir():continue
 for p in root.glob('*-run.json'):
  run=json.loads(p.read_text());name=p.name.removesuffix('-run.json');log=root/(name+'-logs/log.blastFoam')
  if 'target_time_s' not in run:
   fixtures.append({'group':root.name,'receipt_name':p.name,'completed_utc':run.get('completed_utc'),'commands':run.get('commands',[])});continue
  times=re.findall(r'^Time = (\\S+)',log.read_text(errors='replace'),re.M) if log.exists() else []
  rows.append({'group':root.name.removeprefix('continuation-'),'case':name,
   'receipt_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
   'ended':bool(run.get('completed_utc')),'solver_completed':run.get('solver_completed') is True,
   'last_observed_time_s':float(times[-1]) if times else None,'target_time_s':run['target_time_s'],
   'budget_wall_seconds':run['budget_wall_seconds'],'commands':run['commands']})
 if (root/'queue-state.json').exists():queues[root.name]=json.loads((root/'queue-state.json').read_text())
 for p in root.iterdir():
  if not p.is_file() or p.suffix not in ('.py','.json') or p.name.endswith(('-build.json','-run.json')):continue
  metadata.append({'group':root.name.removeprefix('continuation-'),'name':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'text':p.read_text()})
processes=[]
for d in Path('/proc').glob('[0-9]*'):
 try:
  name=(d/'comm').read_text().strip()
  if name in {'blastFoam','blockMesh','setFields','setRefinedFields','checkMesh'}:
   processes.append({'pid':int(d.name),'name':name,'case_directory':str((d/'cwd').resolve())})
 except OSError:pass
print(json.dumps({'captured_utc':datetime.now(timezone.utc).isoformat(),'runs':rows,'queues':queues,'metadata':metadata,'fixtures':fixtures,
 'processes':processes,'disk_free_bytes':shutil.disk_usage(b).free,'memory':subprocess.check_output(['free','-m'],text=True)}))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=15','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',code])],check=True,capture_output=True,text=True)
state=json.loads(r.stdout);out=ROOT/'references/review/round6/remote';out.mkdir(parents=True,exist_ok=True)
stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');dump(out/(stamp+'.json'),state);dump(out/'latest.json',state)
if a.sync_ended:
    for group in sorted({r['group'] for r in state['runs'] if r['ended']}):
        if group=='20261025-basic-r5-v3':continue # Owned by the separate disk observer.
        rows=[r for r in state['runs'] if r['group']==group and r['ended']]
        changed=any(not (ROOT/'references/runs'/group/(r['case']+'-run.json')).exists() or sha256(ROOT/'references/runs'/group/(r['case']+'-run.json'))!=r['receipt_sha256'] for r in rows)
        if changed:subprocess.run([sys.executable,str(ROOT/'tools/sync_reference_runs.py'),'--group',group],cwd=ROOT,check=True)
print(json.dumps({'captured_utc':state['captured_utc'],'running_cfd_processes':len(state['processes']),
    'ended_new_runs':sum(r['ended'] for r in state['runs']),'complete_new_solver_records':sum(r['solver_completed'] for r in state['runs']),
    'disk_free_bytes':state['disk_free_bytes']}))
