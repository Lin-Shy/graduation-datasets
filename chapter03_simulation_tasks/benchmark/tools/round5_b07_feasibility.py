"""Audit real 5 ms checkpoint feasibility without relabelling partial output."""
from pathlib import Path
from datetime import datetime,timezone
import json,re,shlex,subprocess,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,sha256
code='''from pathlib import Path
import hashlib,json,re
root=Path('/home/agent/principia/benchmark-build/continuation-20261022-b07-round3-2');case=root/'B07-2'
log=root/'B07-2-logs/log.blastFoam';text=log.read_text(errors='replace')
blocks=re.findall(r'Time = (\\S+)(.*?)(?=\\nTime = |\\Z)',text,re.S);rows=[]
for stamp,block in blocks:
 m=re.search(r'ExecutionTime = (\\S+) s  ClockTime = (\\S+) s',block)
 if m:rows.append({'physical_s':float(stamp),'cpu_s':float(m[1]),'wall_s':float(m[2])})
checkpoints=[]
for p in case.iterdir():
 try:t=float(p.name)
 except ValueError:continue
 if t>0 and p.is_dir() and all((p/f).is_file() for f in ('p','rho','T','U','alpha.c4','rho.c4','rho.air')):
  checkpoints.append({'physical_s':t,'directory':p.name,'files':[{'path':q.relative_to(case).as_posix(),'sha256':hashlib.sha256(q.read_bytes()).hexdigest()} for q in sorted(p.rglob('*')) if q.is_file()]})
quota={}
for f in ('/sys/fs/cgroup/cpu/cpu.cfs_quota_us','/sys/fs/cgroup/cpu/cpu.cfs_period_us','/sys/fs/cgroup/cpu,cpuacct/cpu.cfs_quota_us','/sys/fs/cgroup/cpu,cpuacct/cpu.cfs_period_us'):
 if Path(f).is_file():quota[f]=Path(f).read_text().strip()
print(json.dumps({'case':str(case),'run':json.loads((root/'B07-2-run.json').read_text()),'log_sha256':hashlib.sha256(log.read_bytes()).hexdigest(),'last_501_completed_step_timings':rows[-501:],'complete_saved_checkpoints':checkpoints,'cgroup_cpu_quota':quota}))
'''
p=subprocess.run(['ssh','-o','BatchMode=yes','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',code])],check=True,capture_output=True,text=True)
a=json.loads(p.stdout);out=ROOT/'references/review/round5/B07-2-feasibility-native.json';dump(out,a)
rows=a['last_501_completed_step_timings'];first,last=rows[0],rows[-1];dt=last['physical_s']-first['physical_s']
checkpoint=max(a['complete_saved_checkpoints'],key=lambda r:r['physical_s']);remaining=.005-checkpoint['physical_s']
result={'captured_utc':datetime.now(timezone.utc).isoformat(),'original_target_s':.005,
    'latest_log_time_s':a['run']['last_log_time_s'],'latest_complete_checkpoint_s':checkpoint['physical_s'],
    'recompute_from_checkpoint_required_s':remaining,'measured_tail':{'first':first,'last':last,'completed_steps':len(rows)-1},
    'conditional_linear_extrapolation_from_saved_checkpoint':{
        'cpu_seconds':remaining/dt*(last['cpu_s']-first['cpu_s']),
        'wall_seconds_under_historical_contention':remaining/dt*(last['wall_s']-first['wall_s'])},
    'interpretation':'A resource estimate, not a guaranteed completion time. Resume must recompute from the complete saved checkpoint; unsaved 3.694 ms state cannot be used.',
    'nested_restart_support':'Hash-authenticated native absolute-clock prefix joining implemented and unit-tested separately; no synthetic extension or shift.',
    'gold_generated':False,'pressure_window_complete':False,
    'evidence':{'path':out.relative_to(ROOT).as_posix(),'sha256':sha256(out)}}
dump(ROOT/'references/review/round5/B07-2-feasibility.json',result)
print(json.dumps(result))
