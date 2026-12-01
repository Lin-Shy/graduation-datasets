"""Run ONLY operator-reviewed reference cases on Linux; not an Agent sandbox.

Each directory has an immutable *-build.json command plan. Existing runs are
refused; interrupted cases are retained for explicit, separately logged restart.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import shutil
import signal
import subprocess
import time


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1048576), b''): h.update(b)
    return h.hexdigest()


def save(path, obj):
    temp = path.with_suffix('.'+str(os.getpid())+'.tmp')
    temp.write_text(json.dumps(obj, indent=2, allow_nan=False)+'\n')
    temp.replace(path)


def environment():
    result = {'uid': os.getuid(), 'date_utc': datetime.now(timezone.utc).isoformat(),
              'python': __import__('sys').version, 'variables': {k:os.environ.get(k) for k in
              ('WM_PROJECT_VERSION','WM_OPTIONS','FOAM_APPBIN','BLAST_DIR','LD_LIBRARY_PATH')}}
    for name in ('blastFoam','blockMesh','setFields','setRefinedFields','checkMesh'):
        path = shutil.which(name)
        result[name] = {'path':path,'sha256':digest(Path(path)) if path else None}
    for key, argv in {'compiler':['g++','--version'], 'libraries':['ldd',shutil.which('blastFoam')],
                      'blast_git':['git','-C','/data/OpenFOAM/blastfoam','rev-parse','HEAD'],
                      'blast_diff':['git','-C','/data/OpenFOAM/blastfoam','diff','--','etc/bashrc'],
                      'foam_git':['git','-C','/data/OpenFOAM/OpenFOAM-9','rev-parse','HEAD']}.items():
        p=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        result[key]={'argv':argv,'exit_code':p.returncode,'output':p.stdout}
    result['library_hashes']={}
    for lib in re.findall(r'=> (/\S+)',result['libraries']['output']):
        if Path(lib).is_file():result['library_hashes'][lib]=digest(Path(lib))
    return result


def run(case, seconds):
    if os.getuid()==0:raise ValueError('nonroot_required')
    record_path=case.parent/(case.name+'-run.json')
    if record_path.exists():raise ValueError('existing_run_refused:'+str(record_path))
    build=json.loads((case.parent/(case.name+'-build.json')).read_text())
    for row in build['input_files']:
        if digest(case/row['path'])!=row['sha256']:raise ValueError('input_changed:'+row['path'])
    logs=case.parent/(case.name+'-logs');logs.mkdir()
    record={'kind':'real_reference_generation_not_yet_validated','case':str(case),
            'build_sha256':digest(case.parent/(case.name+'-build.json')),
            'started_utc':datetime.now(timezone.utc).isoformat(),'commands':[],
            'target_time_s':build['end_time_s'],'budget_wall_seconds':seconds,'uid':os.getuid()}
    env_path=case.parent/(case.name+'-environment.json')
    save(env_path,environment())
    record['environment_file']=env_path.name;record['environment_sha256']=digest(env_path)
    record['runner_sha256']=digest(Path(__file__))
    save(record_path,record)
    def limit():
        os.setsid()
        resource.setrlimit(resource.RLIMIT_AS,(3*1024**3,3*1024**3))
        resource.setrlimit(resource.RLIMIT_FSIZE,(512*1024**2,512*1024**2))
        resource.setrlimit(resource.RLIMIT_CPU,(seconds,seconds+10))
    deadline=time.monotonic()+seconds
    for argv in build['plan']:
        if argv not in ([x] for x in ('blockMesh','setFields','setRefinedFields','checkMesh','blastFoam')):
            raise ValueError('unreviewed_command')
        if shutil.disk_usage(case).free<2*1024**3:
            record['blocked']='disk_reserve_below_2GiB';break
        log=logs/('log.'+argv[0]);start=time.monotonic();timeout=False
        with log.open('wb') as output:
            proc=subprocess.Popen(argv,cwd=case,stdout=output,stderr=subprocess.STDOUT,preexec_fn=limit,
                                  env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'})
            while proc.poll() is None:
                if time.monotonic()>deadline or shutil.disk_usage(case).free<2*1024**3:
                    timeout=True;os.killpg(proc.pid,signal.SIGTERM)
                    try:proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL)
                    break
                time.sleep(2)
            code=proc.wait()
        record['commands'].append({'argv':argv,'exit_code':code,'timed_out':timeout,
             'wall_seconds':time.monotonic()-start,'log':str(log),'sha256':digest(log)})
        save(record_path,record)
        if code or timeout:break
    solver=logs/'log.blastFoam'
    text=solver.read_text(errors='replace') if solver.exists() else ''
    times=re.findall(r'^Time = (\S+)',text,re.M)
    record['last_log_time_s']=float(times[-1]) if times else None
    record['solver_end_marker']=bool(re.search(r'^End\s*$',text,re.M))
    record['solver_completed']=bool(record['commands'] and record['commands'][-1]['argv']==['blastFoam']
        and record['commands'][-1]['exit_code']==0 and record['solver_end_marker']
        and record['last_log_time_s']>=build['end_time_s'])
    record['completed_utc']=datetime.now(timezone.utc).isoformat()
    record['output_files']=[{'path':p.relative_to(case).as_posix(),'sha256':digest(p),'bytes':p.stat().st_size}
                           for p in sorted(case.rglob('*')) if p.is_file()]
    save(record_path,record)
    print(json.dumps({k:v for k,v in record.items() if k!='output_files'}),flush=True)
    return record


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True)
    p.add_argument('--cases',nargs='+',required=True);p.add_argument('--seconds',type=int,default=7200)
    a=p.parse_args();save(a.root/'environment.json',environment())
    for name in a.cases:run(a.root/name,a.seconds)
