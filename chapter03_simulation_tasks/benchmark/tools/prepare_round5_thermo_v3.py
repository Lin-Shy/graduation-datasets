"""Correct the short diagnostic's explicit field-writing schedule in a new group."""
from pathlib import Path
import copy,hashlib,json,re,shutil,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
group='20261025-thermo-r5-v3';out=ROOT/'references/construction'/group;out.mkdir(exist_ok=False)
old=ROOT/'references/construction/20261022-fixed-b02';name='B02-1-early-transient';case=out/name
shutil.copytree(old/'B02-1',case);b=copy.deepcopy(load(old/'B02-1-build.json'))
mesh=ROOT/'references/runs/20261025-basic-r5-v3/B02-1-repeat/constant/polyMesh'
shutil.copytree(mesh,case/'constant/polyMesh')
p=case/'system/controlDict';text=p.read_text();text,n=re.subn(r'\bendTime\s+[^;]+;','endTime 1e-7;',text,count=1)
if n!=1:raise ValueError('end_time_not_changed')
text,n=re.subn(r'\bwriteControl\s+adjustableRunTime\s*;','writeControl timeStep;',text,count=1)
if n!=1:raise ValueError('write_control_not_changed')
text,n=re.subn(r'\bwriteInterval\s+[^;]+;','writeInterval 1;',text,count=1)
if n!=1:raise ValueError('write_interval_not_changed')
if not re.search(r'writeControl timeStep;\s*writeInterval 1;',text):raise ValueError('unverified_write_schedule')
p.write_text(text,encoding='utf8')
b.update(end_time_s=1e-7,plan=[['setFields'],['checkMesh'],['blastFoam']],
    diagnostic={'task_id':'B02-1','only_early_native_steps':True,'original_target_s':.0015,'not_gold':True,
      'purpose':'Locate zero-temperature cells before0.1microsecond with every native step saved.',
      'original_material_and_source_parameters_unchanged':True,'raw_original_input_identity_sha256':b['input_identity_sha256'],
      'mesh_reuse_source':mesh.relative_to(ROOT).as_posix(),
      'previous_v2_failure':'writeInterval decimal literal did not match the old replacement; blockMesh rejected timeStep interval below1. Original failure retained.'})
b['input_files']=[{'path':p.relative_to(case).as_posix(),'sha256':sha256(p)} for p in sorted(case.rglob('*')) if p.is_file()]
b['input_identity_sha256']=hashlib.sha256(json.dumps(b['input_files'],sort_keys=True).encode()).hexdigest();b['condition_id']=name+'-'+b['input_identity_sha256'][:16]
dump(out/(name+'-build.json'),b)
for n in ('run_reference.py','round5_remote_queue.py'):shutil.copyfile(ROOT/'tools'/n,out/n)
dump(out/'plan.json',{'jobs':[{'group':group,'case':name,'wall_seconds':1200}],'maximum_total_cpu_jobs':5,
    'maximum_wall_seconds':14400,'disk_reserve_bytes':2*1024**3,'scope':'short_diagnostic_only'})
with tarfile.open(out.with_name(group+'-input.tar.gz'),'w:gz') as tar:
    for p in out.iterdir():tar.add(p,arcname=p.name)
print('prepared',name)
