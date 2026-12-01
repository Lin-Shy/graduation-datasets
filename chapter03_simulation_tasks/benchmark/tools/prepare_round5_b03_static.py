"""Isolate AMR's contribution; this is not an accepted original-task solution."""
from pathlib import Path
import copy,hashlib,json,shutil,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from tools.build_gold_cases import header
GROUP='20261025-b03-static-diagnostic-v2'
out=ROOT/'references/construction'/GROUP;out.mkdir(exist_ok=False)
jobs=[]
for task in ('B03-1','B03-2'):
    name=task+'-static-initial-mesh';case=out/name;case.mkdir()
    source=ROOT/'references/runs/20261022-v1'/task
    b=copy.deepcopy(load(source.parent/(task+'-build.json')))
    for d in ('0','constant','system'):shutil.copytree(source/d,case/d)
    # The complete setRefinedFields-initialized 0 mesh/fields are copied byte for
    # byte, so disabling subsequent AMR does not change initial discretisation.
    (case/'constant/dynamicMeshDict').write_text(header('dynamicMeshDict')+'dynamicFvMesh staticFvMesh;\n',encoding='utf8')
    b['diagnostic']={'task_id':task,'original_case':source.relative_to(ROOT).as_posix(),
        'original_build_sha256':sha256(source.parent/(task+'-build.json')),
        'change':'disable runtime refinement/remapping ONLY; preserve exact initialized 0 mesh and fields',
        'not_original_task_success':True,'not_gold_replacement':True,
        'initial_snapshot':[{'path':p.relative_to(source).as_posix(),'sha256':sha256(p)} for p in sorted((source/'0').rglob('*')) if p.is_file()]}
    b['plan']=[['checkMesh'],['blastFoam']]
    b['input_files']=[{'path':p.relative_to(case).as_posix(),'sha256':sha256(p)} for p in sorted(case.rglob('*')) if p.is_file()]
    b['input_identity_sha256']=hashlib.sha256(json.dumps(b['input_files'],sort_keys=True).encode()).hexdigest()
    b['condition_id']=name+'-'+b['input_identity_sha256'][:16]
    dump(out/(name+'-build.json'),b);jobs.append({'group':GROUP,'case':name,'wall_seconds':3600})
for name in ('run_reference.py','round5_remote_queue.py'):shutil.copyfile(ROOT/'tools'/name,out/name)
dump(out/'plan.json',{'jobs':jobs,'maximum_total_cpu_jobs':5,'maximum_wall_seconds':14400,'disk_reserve_bytes':2*1024**3})
with tarfile.open(out.with_name(GROUP+'-input.tar.gz'),'w:gz') as tar:
    for p in out.iterdir():tar.add(p,arcname=p.name)
print('prepared',len(jobs))
