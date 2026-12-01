"""Read immutable completed checkpoints of live controls, never mark a run done."""
from pathlib import Path
from datetime import datetime,timezone
import json,shlex,subprocess,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.foam_mesh import read_mesh
from evaluator.phase_closure import phase_closure
from tools.audit_reference_runs import LAYOUT
out=ROOT/'references/review/round5/checkpoints';out.mkdir(exist_ok=True)
remote='/home/agent/principia/benchmark-build/continuation-20261025-b03-static-diagnostic-v2'
code='''from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,tarfile
r=Path(%r);rows=[]
archive=r/'round5-readonly-checkpoints.tar.gz'
with tarfile.open(archive.with_suffix('.tmp'),'w:gz',compresslevel=1) as tar:
 for task in ('B03-1','B03-2'):
  name=task+'-static-initial-mesh';case=r/name
  log=(r/(name+'-logs/log.blastFoam')).read_text(errors='replace')
  times=re.findall(r'^Time = (\\S+)',log,re.M)
  latest=float(times[-1]) if times else 0
  if latest<=.00011:continue
  files=[]
  for phase in ('RDX','tnt','gas'):
   p=case/'0.0001'/('alpha.'+phase)
   raw=p.read_bytes();digest=hashlib.sha256(raw).hexdigest()
   tar.add(p,arcname=task+'/0.0001/'+p.name,recursive=False)
   if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise RuntimeError('checkpoint_changed_during_read')
   files.append({'path':'0.0001/'+p.name,'sha256':digest})
  build=r/(name+'-build.json');tar.add(build,arcname=task+'/build.json',recursive=False)
  rows.append({'task_id':task,'checkpoint_time_s':.0001,'last_observed_solver_time_s':latest,
    'files':files,'capture_scope':'Completed native checkpoint of an active independent diagnostic; not full Gold.'})
 info={'captured_utc':datetime.now(timezone.utc).isoformat(),'checkpoints':rows,'run_completion_claim':False}
 meta=r/'checkpoint-capture.json';meta.write_text(json.dumps(info,indent=2)+'\\n');tar.add(meta,arcname='capture.json')
archive.with_suffix('.tmp').replace(archive)
print(json.dumps(info))
'''%remote
r=subprocess.run(['ssh','-o','BatchMode=yes','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',code])],capture_output=True,text=True,check=True)
capture=json.loads(r.stdout);stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');dest=out/stamp;dest.mkdir()
archive=dest/'native-checkpoints.tar.gz';subprocess.run(['scp','-q','yan_yun_agent:'+remote+'/round5-readonly-checkpoints.tar.gz',str(archive)],check=True)
with tarfile.open(archive) as tar:
    for m in tar.getmembers():
        p=Path(m.name)
        if p.is_absolute() or '..' in p.parts or not m.isfile():raise ValueError('unsafe_checkpoint_export')
    tar.extractall(dest,filter='data')
rows=[]
for item in capture['checkpoints']:
    task=item['task_id'];old=ROOT/'references/runs/20261022-v1'/task;case=dest/task
    b=load(case/'build.json');n=read_mesh(old/'0/polyMesh',LAYOUT)['cell_count']
    if not all(sha256(old/x['path'])==x['sha256'] for x in b['diagnostic']['initial_snapshot']):raise ValueError('initial_mesh_or_fields_not_original')
    for f in item['files']:
        if sha256(case/f['path'])!=f['sha256']:raise ValueError('checkpoint_hash_mismatch')
    result=phase_closure(case/'0.0001',['RDX','tnt','gas'],n,LAYOUT)
    dynamic_mesh=read_mesh(old/'0.0001/polyMesh',LAYOUT)
    original=phase_closure(old/'0.0001',['RDX','tnt','gas'],dynamic_mesh['cell_count'],LAYOUT)
    rows.append({**item,'static_closure':result,'original_dynamic_closure_at_same_time':original,
        'initial_mesh_and_fields_byte_identical_to_original':True,
        'AMR_necessary_for_observed_closure_failure':False if result['maximum_absolute_residual']>0 else None,
        'initial_cells':n,'files':[{'path':(case/f['path']).relative_to(ROOT).as_posix(),'sha256':f['sha256']} for f in item['files']],
        'interpretation':'Failure on the same initialized mesh without runtime AMR disproves that AMR is necessary for this closure failure. It does not uniquely identify the cause or approve a modified solver.'})
dump(out/'B03-static-checkpoint-analysis.json',{'captured_utc':capture['captured_utc'],'tasks':rows,'source_archive_sha256':sha256(archive),'original_task_success':False})
print(json.dumps(rows,ensure_ascii=True))
