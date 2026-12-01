"""Measure current original-window B07-2 continuation; no guessed completion."""
from pathlib import Path
from datetime import datetime,timezone
import json,re,shlex,subprocess,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,sha256
code='''from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
r=Path('/home/agent/principia/benchmark-build/continuation-20261025-b07-r5-2');c=r/'B07-2';p=r/'B07-2-logs/log.blastFoam'
raw=p.read_bytes();text=raw.decode(errors='replace');rows=[]
for stamp,block in re.findall(r'Time = (\\S+)(.*?)(?=\\nTime = |\\Z)',text,re.S):
 m=re.search(r'ExecutionTime = (\\S+) s  ClockTime = (\\S+) s',block)
 if m:rows.append({'physical_s':float(stamp),'cpu_s':float(m[1]),'wall_s':float(m[2])})
saved=[]
for folder in c.iterdir():
 try:t=float(folder.name)
 except ValueError:continue
 if t>0 and folder.is_dir() and all((folder/f).is_file() for f in ('p','rho','T','U','alpha.c4','lambda.c4','rho.c4','rho.air','uniform/time')):
  saved.append({'time_s':t,'files':[{'path':p.relative_to(c).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(folder.rglob('*')) if p.is_file()]})
print(json.dumps({'captured_utc':datetime.now(timezone.utc).isoformat(),'run_receipt':json.loads((r/'B07-2-run.json').read_text()),'log_snapshot_sha256':hashlib.sha256(raw).hexdigest(),'completed_steps_tail':rows[-501:],'complete_saved_checkpoints':saved}))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',code])],capture_output=True,text=True,check=True)
d=json.loads(r.stdout);out=ROOT/'references/review/round5';stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');native=out/('B07-2-live-native-'+stamp+'.json');dump(native,d)
run=d['run_receipt'];tail=d['completed_steps_tail'];first,last=tail[0],tail[-1];target=.005
if run['target_time_s']!=target:raise ValueError('original_target_changed')
dt=last['physical_s']-first['physical_s'];estimate=(target-last['physical_s'])/dt*(last['wall_s']-first['wall_s']) if dt>0 else None
elapsed=(datetime.fromisoformat(d['captured_utc'])-datetime.fromisoformat(run['started_utc'])).total_seconds();remaining=run['budget_wall_seconds']-elapsed
result={'captured_utc':d['captured_utc'],'original_target_s':target,'latest_completed_step_s':last['physical_s'],
    'latest_complete_saved_checkpoint_s':max((r['time_s'] for r in d['complete_saved_checkpoints']),default=None),
    'remaining_physical_window_s':max(0,target-last['physical_s']),'current_allotted_wall_budget_s':run['budget_wall_seconds'],
    'elapsed_wall_s':elapsed,'remaining_allotted_wall_s':max(0,remaining),
    'conditional_remaining_wall_estimate_s':estimate,'conditional_estimate_fits_current_budget':estimate<=remaining if estimate is not None else None,
    'full_original_window_complete':run.get('solver_completed') is True,'receipt_ended':bool(run.get('completed_utc')),
    'gold_registration_allowed_by_this_estimate':False,'native_observation':{'path':native.relative_to(ROOT).as_posix(),'sha256':sha256(native)},
    'scope':'Linear extrapolation of500 actual completed step timings under current contention, not a promise. Only a completed5ms authenticated native run may be registered as Gold; unfinished tail is not a restart checkpoint.'}
dump(out/'B07-2-live-feasibility.json',result);print(json.dumps({k:result[k] for k in ('captured_utc','latest_completed_step_s','remaining_allotted_wall_s','conditional_remaining_wall_estimate_s','conditional_estimate_fits_current_budget')}))
