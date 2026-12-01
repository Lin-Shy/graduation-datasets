"""Stop only new static controls once their specific diagnostic is answered."""
from pathlib import Path
import json,shlex,subprocess,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
p=ROOT/'references/review/round5/checkpoints/B03-static-checkpoint-analysis.json';e=load(p)
if len(e['tasks'])!=2 or not all(t['AMR_necessary_for_observed_closure_failure'] is False for t in e['tasks']):raise SystemExit('diagnostic_not_answered')
expected={r['task_id']:{Path(f['path']).name:f['sha256'] for f in r['files']} for r in e['tasks']}
code='''from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,signal
root=Path('/home/agent/principia/benchmark-build/continuation-20261025-b03-static-diagnostic-v2')
expected=%r;stopped=[]
for task,files in expected.items():
 case=root/(task+'-static-initial-mesh')
 for name,digest in files.items():
  if hashlib.sha256((case/'0.0001'/name).read_bytes()).hexdigest()!=digest:raise RuntimeError('checkpoint_changed')
 for proc in Path('/proc').glob('[0-9]*'):
  try:
   if (proc/'comm').read_text().strip()!='blastFoam' or (proc/'cwd').resolve()!=case:continue
   pid=int(proc.name);os.kill(pid,signal.SIGTERM);stopped.append({'task_id':task,'pid':pid,'signal':'SIGTERM','case_directory':str(case)})
  except FileNotFoundError:continue
receipt={'utc':datetime.now(timezone.utc).isoformat(),'stopped':stopped,
 'reason':'Both identical-initial-state static controls already demonstrate phase closure failure at0.1ms; AMR is not necessary for the failure. Preserve native checkpoint and all partial output.',
 'original_physical_target_unchanged':True,'original_task_success':False,'new_complete_gold':0,
 'local_checkpoint_analysis_sha256':%r}
(root/'diagnostic-question-answered-stop.json').write_text(json.dumps(receipt,indent=2)+'\\n');print(json.dumps(receipt))
'''%(expected,sha256(p))
r=subprocess.run(['ssh','-o','BatchMode=yes','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',code])],capture_output=True,text=True,check=True)
dump(ROOT/'references/review/round5/B03-static-controlled-stop.json',json.loads(r.stdout));print(r.stdout)
