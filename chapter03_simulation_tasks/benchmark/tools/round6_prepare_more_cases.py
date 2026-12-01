"""Continue authorized author candidates and an observation-only RK diagnostic."""
from pathlib import Path
import copy,hashlib,json,shlex,shutil,subprocess,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from tools.prepare_round5_basic import OBS
GROUP='20261027-construction-r6';out=ROOT/'references/construction'/GROUP;out.mkdir(exist_ok=False)
jobs=[]
for task in ('A07','A04'):
    original=task+'-inspired-author-v1';name=task+'-inspired-author-r6'
    old=ROOT/'references/construction/20261025-advanced-author-candidates';case=out/name;shutil.copytree(old/original,case)
    b=copy.deepcopy(load(old/(original+'-build.json')))
    # Keep the complete declared physical window, all material and geometry bytes.
    p=case/'system/controlDict';text=p.read_text();p.write_text(text[:text.rfind('}')]+OBS+'\n}\n',encoding='utf8')
    b.update(candidate_identity=name,plan=[['blockMesh'],['setFields'],['checkMesh'],['blastFoam']],
        original_candidate_build={'path':(old/(original+'-build.json')).relative_to(ROOT).as_posix(),'sha256':sha256(old/(original+'-build.json'))},
        diagnostic={'not_gold':True,'scientific_eligibility':'blocked_by_unresolved_common_C4_thermodynamics','purpose':'Complete bounded author-only construction attempt with actual native source, wall/sensor and mass/extrema evidence. Never replaces the experimental task.'})
    b['input_files']=[{'path':p.relative_to(case).as_posix(),'sha256':sha256(p)} for p in sorted(case.rglob('*')) if p.is_file()]
    b['input_identity_sha256']=hashlib.sha256(json.dumps(b['input_files'],sort_keys=True).encode()).hexdigest();b['condition_id']=name+'-'+b['input_identity_sha256'][:16]
    dump(out/(name+'-build.json'),b);jobs.append({'group':GROUP,'case':name,'wall_seconds':5400})
# All observation-only source modifications are isolated in the hashed interposer.
old=ROOT/'references/construction/20261027-thermo-r6';original='B02-1-early-observe';name='B02-1-early-activationTrace';case=out/name;shutil.copytree(old/original,case)
b=load(old/(original+'-build.json'));lib=load(ROOT/'references/review/round6/native-activation-trace-build-v2/build-receipt.json')
b['diagnostic'].update(library=lib['remote_root']+'/libRound6ThermoTrace.so',library_sha256=lib['library_sha256'],purpose='Observation-only RK/activation path trace; native output byte comparison is mandatory.')
dump(out/(name+'-build.json'),b)
runner=(old/'run_reference.py').read_text()
# Standard author construction has no intervention; only the early observation
# case supplies a diagnostic thermal_trace_mode.
runner=runner.replace("diagnostic['thermal_trace_mode']!='native'","diagnostic.get('thermal_trace_mode','native')!='native'")
(out/'run_reference.py').write_text(runner,encoding='utf8');shutil.copyfile(ROOT/'tools/dispatch_reference.py',out/'dispatch_reference.py')
queue=(ROOT/'tools/round5_remote_queue.py').read_text().replace("r'20261025-[a-z0-9-]+'","r'20261027-[a-z0-9-]+'");(out/'round6_remote_queue.py').write_text(queue,encoding='utf8')
dump(out/'plan.json',{'jobs':jobs,'maximum_total_cpu_jobs':2,'maximum_wall_seconds':14400,'disk_reserve_bytes':2*1024**3,'scope':'Independent authorized author candidates only; no official task replacement, no experiment data, no Agent runs.'})
archive=out.with_name(GROUP+'-input.tar.gz')
with tarfile.open(archive,'w:gz') as tar:
    for p in out.iterdir():tar.add(p,arcname=p.name)
remote='/home/agent/principia/benchmark-build/continuation-'+GROUP
subprocess.run(['scp','-q',str(archive),'yan_yun_agent:/home/agent/principia/benchmark-build/'],check=True)
code="""from pathlib import Path
import tarfile
target=Path(%r)
if target.exists():raise SystemExit('existing_group_refused')
with tarfile.open(%r) as tar:
 for m in tar.getmembers():
  if Path(m.name).is_absolute() or '..' in Path(m.name).parts or not(m.isfile() or m.isdir()):raise ValueError('unsafe_archive')
 target.mkdir();tar.extractall(target,filter='data')
"""%(remote,'/home/agent/principia/benchmark-build/'+archive.name)
subprocess.run(['ssh','-o','BatchMode=yes','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',code])],check=True)
env='source /data/OpenFOAM/OpenFOAM-9/etc/bashrc; source /data/OpenFOAM/blastfoam/etc/bashrc; '
for label,args in [('early-activation',[remote+'/dispatch_reference.py','--root',remote,'--queue','early-activation','--seconds','240',name]),('authors',[remote+'/round6_remote_queue.py'])]:
    r=subprocess.run(['ssh','-o','BatchMode=yes','yan_yun_agent',env+shlex.join(['/data/miniconda3/bin/python3',*args])],check=True,capture_output=True,text=True)
    dump(ROOT/'references/review/round6'/('construction-dispatch-'+label+'.json'),{'group':GROUP,'archive_sha256':sha256(archive),'dispatch':json.loads(r.stdout)})
    print(label,r.stdout)
