"""One-step native temperature-field diagnosis; never a full task Gold."""
from pathlib import Path
import copy,hashlib,json,re,shutil,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
GROUP='20261025-thermo-r5-v2';out=ROOT/'references/construction'/GROUP;out.mkdir(exist_ok=False)
old=ROOT/'references/construction/20261022-fixed-b02';name='B02-1-early-transient';case=out/name
shutil.copytree(old/'B02-1',case);b=copy.deepcopy(load(old/'B02-1-build.json'))
p=case/'system/controlDict';text=p.read_text();text=re.sub(r'endTime 0.0015;', 'endTime 1e-7;',text)
text=text.replace('writeControl adjustableRunTime;', 'writeControl timeStep;')
text=re.sub(r'writeInterval 0.0003;', 'writeInterval 1;',text,count=1)
p.write_text(text,encoding='utf8')
b.update(end_time_s=1e-7,diagnostic={'task_id':'B02-1','only_early_native_steps':True,
    'original_target_s':.0015,'not_gold':True,'purpose':'Locate native T=0 early-step cells in the original two-phase material representation; preserve stepwise fields; no clipping or altered caloric coefficients; native pressure prefix must be compared before attributing these fields to the original early trajectory.'})
b['input_files']=[{'path':p.relative_to(case).as_posix(),'sha256':sha256(p)} for p in sorted(case.rglob('*')) if p.is_file()]
b['input_identity_sha256']=hashlib.sha256(json.dumps(b['input_files'],sort_keys=True).encode()).hexdigest()
b['condition_id']=name+'-'+b['input_identity_sha256'][:16];dump(out/(name+'-build.json'),b)
for n in ('run_reference.py','round5_remote_queue.py'):shutil.copyfile(ROOT/'tools'/n,out/n)
dump(out/'plan.json',{'jobs':[{'group':GROUP,'case':name,'wall_seconds':1200}],
    'maximum_total_cpu_jobs':5,'maximum_wall_seconds':14400,'disk_reserve_bytes':2*1024**3})
with tarfile.open(out.with_name(GROUP+'-input.tar.gz'),'w:gz') as tar:
    for p in out.iterdir():tar.add(p,arcname=p.name)
print(name)
