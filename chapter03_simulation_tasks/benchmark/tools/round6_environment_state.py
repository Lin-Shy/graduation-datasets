"""Timestamped local/remote read-only Git and resource observations."""
from pathlib import Path
from datetime import datetime,timezone
import json,shlex,subprocess,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump
out=ROOT/'references/review/round6/environment';out.mkdir(exist_ok=True)
code='''from pathlib import Path
import json,subprocess,shutil,os
roots=['/data/OpenFOAM/blastfoam','/home/agent/principia','/home/agent/principia/PrincipiaBlastFoam-DSH'];git=[]
for root in roots:
 if not Path(root).is_dir():git.append({'root':root,'exists':False});continue
 row={'root':root,'exists':True}
 for label,args in [('head',['rev-parse','HEAD']),('status',['status','--short'])]:
  r=subprocess.run(['git','-C',root,*args],capture_output=True,text=True);row[label]={'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
 git.append(row)
print(json.dumps({'uid':os.getuid(),'git':git,'disk_free_bytes':shutil.disk_usage('/home/agent/principia/benchmark-build').free,
 'memory':subprocess.check_output(['free','-m'],text=True)}))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=15','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',code])],capture_output=True,text=True,timeout=45,check=True)
local=[]
for root in (ROOT,ROOT.parents[2],ROOT.parents[2]/'PrincipiaBlastFoam-DSH'):
    row={'root':str(root)}
    for key,args in (('head',['rev-parse','HEAD']),('status',['status','--short'])):
        p=subprocess.run(['git',*args],cwd=root,capture_output=True,text=True);row[key]={'exit_code':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
    local.append(row)
stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
value={'captured_utc':datetime.now(timezone.utc).isoformat(),'local':local,'remote':json.loads(r.stdout),
    'scope':'Read-only. Existing user changes and other active user work are preserved. No commit/push/reset/clean.'}
dump(out/(stamp+'.json'),value);dump(out/'latest.json',value);print('Git/resource snapshots archived',value['captured_utc'])
