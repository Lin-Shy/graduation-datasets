"""Same-model five-step physical screens for all10 priority Basic variants.

Separate diagnostics, never replacements for original1.5ms Gold windows.
"""
from pathlib import Path
import copy,hashlib,json,re,shutil,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from tools.prepare_round5_basic import OBS
group='20261025-priority-early-physics';out=ROOT/'references/construction'/group;out.mkdir(exist_ok=False);jobs=[]
for family in (2,4,5,8,9):
    for variant in (1,2):
        task=f'B{family:02}-{variant}';parent=ROOT/f'references/construction/20261022-fixed-b{family:02}'
        old=ROOT/f'references/runs/20261022-fixed-b{family:02}'/task
        b=copy.deepcopy(load(parent/(task+'-build.json')));name=task+'-early-physics';case=out/name
        shutil.copytree(parent/task,case);shutil.copytree(old/'constant/polyMesh',case/'constant/polyMesh')
        p=case/'system/controlDict';text=p.read_text()
        text,n=re.subn(r'\bendTime\s+[^;]+;','endTime 8.92992e-8;',text,count=1)
        if n!=1:raise ValueError('missing_endTime')
        text,n=re.subn(r'\bwriteControl\s+adjustableRunTime\s*;','writeControl timeStep;',text,count=1)
        if n!=1:raise ValueError('missing_writeControl')
        text,n=re.subn(r'\bwriteInterval\s+[^;]+;','writeInterval 1;',text,count=1)
        if n!=1:raise ValueError('missing_writeInterval')
        if not text.rstrip().endswith('}'):raise ValueError('unknown_control_layout')
        text=text.rstrip()[:-1]+OBS+'}\n';p.write_text(text,encoding='utf8')
        b.update(end_time_s=8.92992e-8,plan=[['setFields'],['checkMesh'],['blastFoam']],
            diagnostic={'task_id':task,'original_target_s':.0015,'not_original_task_success':True,'gold_generated':False,
                'scope':'Predeclared five native early steps with original material/source/geometry. Source-region positivity/activation diagnostic; not task sensitivity validation.',
                'original_build':{'path':(parent/(task+'-build.json')).relative_to(ROOT).as_posix(),'sha256':sha256(parent/(task+'-build.json'))},
                'original_mesh_reused':{'path':old.relative_to(ROOT).as_posix(),'mesh_files':[{'path':p.relative_to(old).as_posix(),'sha256':sha256(p)} for p in sorted((old/'constant/polyMesh').glob('*')) if p.is_file()]}})
        b['input_files']=[{'path':p.relative_to(case).as_posix(),'sha256':sha256(p)} for p in sorted(case.rglob('*')) if p.is_file()]
        b['input_identity_sha256']=hashlib.sha256(json.dumps(b['input_files'],sort_keys=True).encode()).hexdigest();b['condition_id']=name+'-'+b['input_identity_sha256'][:16]
        dump(out/(name+'-build.json'),b);jobs.append({'group':group,'case':name,'wall_seconds':1200})
for name in ('run_reference.py','round5_remote_queue.py'):shutil.copyfile(ROOT/'tools'/name,out/name)
dump(out/'plan.json',{'jobs':jobs,'maximum_total_cpu_jobs':5,'maximum_wall_seconds':14400,'disk_reserve_bytes':2*1024**3,'scope':'Early physical screens only, not full Gold generation.'})
with tarfile.open(out.with_name(group+'-input.tar.gz'),'w:gz') as tar:
    for p in out.iterdir():tar.add(p,arcname=p.name)
print('prepared priority screens',len(jobs))
