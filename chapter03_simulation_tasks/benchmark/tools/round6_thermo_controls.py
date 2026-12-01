"""Prepare and dispatch isolated causal controls, preserving every original case."""
from pathlib import Path
import copy,hashlib,json,shlex,shutil,subprocess,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
GROUP='20261027-thermo-r6';REMOTE='/home/agent/principia/benchmark-build/continuation-'+GROUP
LIB='/home/agent/principia/benchmark-build/diagnostic-20261027-thermo-trace-v1/libRound6ThermoTrace.so'
out=ROOT/'references/construction'/GROUP;out.mkdir(exist_ok=False)
libsha=load(ROOT/'references/review/round6/native-trace-build/build-receipt.json')['library_sha256']
jobs=[]
for window,modes in [('early',['native','observe','noEnergyReset']),('full',['observe','noEnergyReset'])]:
    old=ROOT/'references/construction'/('20261025-priority-early-physics' if window=='early' else '20261022-fixed-b02')
    original='B02-1-early-physics' if window=='early' else 'B02-1'
    for mode in modes:
        name='B02-1-'+window+'-'+mode;case=out/name;shutil.copytree(old/original,case)
        b=copy.deepcopy(load(old/(original+'-build.json')))
        b['diagnostic']={'original_task_id':'B02-1','original_build':{'path':(old/(original+'-build.json')).relative_to(ROOT).as_posix(),'sha256':sha256(old/(original+'-build.json'))},
            'not_gold':True,'thermal_trace_mode':mode,'library':LIB if mode!='native' else None,
            'library_sha256':libsha if mode!='native' else None,
            'scope':'Observe preserves native operations. noEnergyReset deliberately suppresses internal AND boundary enthalpy reset, retaining native TLow=0. This causal intervention is not a physically accepted alternative model.'}
        b['input_files']=[{'path':p.relative_to(case).as_posix(),'sha256':sha256(p)} for p in sorted(case.rglob('*')) if p.is_file()]
        # Physics bytes remain the original input; distinct diagnostic identity binds the intervention too.
        b['diagnostic_identity_sha256']=hashlib.sha256(json.dumps(b['diagnostic'],sort_keys=True).encode()).hexdigest()
        dump(out/(name+'-build.json'),b);jobs.append({'case':name,'window':window,'mode':mode})
runner=(ROOT/'tools/run_reference.py').read_text(encoding='utf8')
old="env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'})"
new="env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1',**(thermo_env if argv==['blastFoam'] else {})})"
assert runner.count(old)==1;runner=runner.replace(old,new)
needle="    logs=case.parent/(case.name+'-logs');logs.mkdir()"
insert="""    diagnostic=build['diagnostic'];thermo_env={}
    if diagnostic['thermal_trace_mode']!='native':
        lib=Path(diagnostic['library'])
        if digest(lib)!=diagnostic['library_sha256']:raise ValueError('diagnostic_library_hash')
        thermo_env={'LD_PRELOAD':str(lib),'ROUND6_THERMO_MODE':diagnostic['thermal_trace_mode']}
    logs=case.parent/(case.name+'-logs');logs.mkdir()"""
assert runner.count(needle)==1;runner=runner.replace(needle,insert)
runner=runner.replace("'target_time_s':build['end_time_s']","'thermo_diagnostic':diagnostic,'solver_environment_override':thermo_env,'target_time_s':build['end_time_s']",1)
(out/'run_reference.py').write_text(runner,encoding='utf8')
shutil.copyfile(ROOT/'tools/dispatch_reference.py',out/'dispatch_reference.py')
dump(out/'plan.json',{'jobs':jobs,'original_input_bytes_preserved':True,'maximum_parallel_solvers':2,'full_window_s':.0015,'new_official_gold':False})
archive=out.with_name(GROUP+'-input.tar.gz')
with tarfile.open(archive,'w:gz') as tar:
    for p in out.iterdir():tar.add(p,arcname=p.name)
subprocess.run(['scp','-q',str(archive),'yan_yun_agent:/home/agent/principia/benchmark-build/'],check=True)
code="""from pathlib import Path
import tarfile
target=Path(%r)
if target.exists():raise SystemExit('existing_group_refused')
with tarfile.open(%r) as tar:
 for m in tar.getmembers():
  if Path(m.name).is_absolute() or '..' in Path(m.name).parts or not(m.isfile() or m.isdir()):raise ValueError('unsafe_archive')
 target.mkdir();tar.extractall(target,filter='data')
"""%(REMOTE,'/home/agent/principia/benchmark-build/'+archive.name)
subprocess.run(['ssh','-o','BatchMode=yes','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',code])],check=True)
command='source /data/OpenFOAM/OpenFOAM-9/etc/bashrc; source /data/OpenFOAM/blastfoam/etc/bashrc; '+shlex.join(['/data/miniconda3/bin/python3',REMOTE+'/dispatch_reference.py','--root',REMOTE,'--queue','early','--seconds','240',*[j['case'] for j in jobs if j['window']=='early']])
r=subprocess.run(['ssh','-o','BatchMode=yes','yan_yun_agent',command],capture_output=True,text=True,check=True)
dump(ROOT/'references/review/round6/thermal-control-dispatch.json',{'group':GROUP,'input_archive_sha256':sha256(archive),'dispatch':json.loads(r.stdout)})
print(r.stdout)
