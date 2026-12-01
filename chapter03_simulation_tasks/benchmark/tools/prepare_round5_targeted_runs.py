"""Matched-physics diagnostic controls, never replacements of original tasks."""
from pathlib import Path
import copy,hashlib,json,shutil,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
GROUP='20261025-targeted-r5';out=ROOT/'references/construction'/GROUP;out.mkdir(exist_ok=False)
jobs=[]
for task,group,name in [('A10','20261022-conservative','A10-dual-sampling'),('B10-1','20261022-fixed-b10','B10-1-timehalf')]:
    old=ROOT/'references/construction'/group;case=out/name
    shutil.copytree(old/task,case);b=copy.deepcopy(load(old/(task+'-build.json')))
    path=case/'system/controlDict';text=path.read_text()
    if task=='A10':
        points=' '.join('('+' '.join(map(str,p))+')' for p in b['probes_m'])
        observer='''
    nearestCellProbes
    {
        type probes; libs ("libsampling.so");
        writeControl timeStep; writeInterval 1;
        fields (p); probeLocations ('''+points+''');
        fixedLocations true; interpolationScheme cell;
    }
'''
        close=text.rfind('}');text=text[:close]+observer+text[close:]
        purpose='Same physics/grid/source/time integration; add co-located nearest-cell observation alongside unchanged native cellPoint probes to isolate sampling sensitivity.'
    else:
        text=text.replace('maxCo 0.5;','maxCo 0.25;').replace('maxDeltaT 1e-6;','maxDeltaT 5e-7;')
        purpose='Same original unstable physical model and spatial scheme; halve maxCo and maxDeltaT, keep full original3ms window. Not an original-task Gold replacement.'
    path.write_text(text,encoding='utf8')
    b['diagnostic']={'task_id':task,'purpose':purpose,'not_original_task_success':True,
        'original_build':{'path':(old/(task+'-build.json')).relative_to(ROOT).as_posix(),'sha256':sha256(old/(task+'-build.json'))}}
    b['input_files']=[{'path':p.relative_to(case).as_posix(),'sha256':sha256(p)} for p in sorted(case.rglob('*')) if p.is_file()]
    b['input_identity_sha256']=hashlib.sha256(json.dumps(b['input_files'],sort_keys=True).encode()).hexdigest()
    b['condition_id']=name+'-'+b['input_identity_sha256'][:16]
    dump(out/(name+'-build.json'),b);jobs.append({'group':GROUP,'case':name,'wall_seconds':3600 if task=='A10' else 7200})
for n in ('run_reference.py','round5_remote_queue.py'):shutil.copyfile(ROOT/'tools'/n,out/n)
dump(out/'plan.json',{'jobs':jobs,'maximum_total_cpu_jobs':5,'maximum_wall_seconds':21600,'disk_reserve_bytes':2*1024**3})
with tarfile.open(out.with_name(GROUP+'-input.tar.gz'),'w:gz') as tar:
    for p in out.iterdir():tar.add(p,arcname=p.name)
print('prepared',len(jobs))
