"""Linux nonroot, one bounded smoke/full operation with immutable source hashes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time


def save(p,d):
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(d,indent=2)+'\n');tmp.replace(p)


def run(package,phase):
    if os.name!='posix' or os.getuid()==0:raise SystemExit('Linux nonroot required')
    spec=json.loads((package/'specification.json').read_text());source=package/'case'
    for r in spec['input_files']:
        assert hashlib.sha256((source/r['path']).read_bytes()).hexdigest()==r['sha256'],'Input changed: '+r['path']
    for name in ['blockMesh','setFields','checkMesh','decomposePar','mpirun','blastFoam']:
        assert shutil.which(name),'Missing '+name
    assert shutil.disk_usage(package).free>10*1024**3,'Need 10GiB free'
    ranks=spec['runtime']['mpi_ranks']
    assert len(os.sched_getaffinity(0))>=ranks,'Insufficient CPUs for fixed execution'
    for other in ['smoke','full']:
        p=package/(other+'-run.json')
        if p.exists():
            previous=json.loads(p.read_text())
            if previous.get('finished_at') is None:raise SystemExit('Existing active or interrupted run requires inspection')
    if phase=='full':
        smoke=json.loads((package/'smoke-run.json').read_text())
        assert smoke.get('completed') and not smoke.get('health_failure'),'Smoke must pass before full run'
    case=package/(phase+'-case');receipt=package/(phase+'-run.json')
    if case.exists() or receipt.exists():raise SystemExit('Existing attempt refused')
    shutil.copytree(source,case)
    if phase=='smoke':
        p=case/'system/controlDict';s=p.read_text().replace('endTime 0.05;','endTime 0.0002;').replace('writeInterval 0.005;','writeInterval 0.0001;');p.write_text(s)
    budget=1800 if phase=='smoke' else 86400
    record={'phase':phase,'pid':os.getpid(),'uid':os.getuid(),'started_at':time.time(),'budget_s':budget,'commands':[],
      'completed':False,'health_failure':None,'input_manifest_sha256':spec['input_manifest_sha256'],
      'environment':{k:os.getenv(k) for k in ['WM_PROJECT_VERSION','WM_OPTIONS','FOAM_APPBIN','BLAST_DIR']},
      'actual_inputs':[{'path':str(p.relative_to(case)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(case.rglob('*')) if p.is_file()]}
    save(receipt,record);deadline=time.monotonic()+budget
    plans=[['blockMesh'],['setFields'],['checkMesh']]
    if ranks>1:plans.extend([['decomposePar'],['mpirun','-np',str(ranks),'blastFoam','-parallel']])
    else:plans.append(['blastFoam'])
    for i,argv in enumerate(plans):
        log=package/(phase+'-'+str(i)+'-'+argv[0]+'.log');record['commands'].append({'argv':argv,'log':log.name,'started_at':time.time()});save(receipt,record)
        with log.open('wb') as f:
            child=subprocess.Popen(argv,cwd=case,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
            offset=0;tail=''
            while child.poll() is None:
                time.sleep(.5)
                with log.open('rb') as read:
                    read.seek(offset);new=read.read();offset=read.tell()
                tail=(tail+new.decode(errors='replace'))[-12000:]
                if 'blastFoam' in argv:
                    temps=[float(x) for x in re.findall(r'min\(T\):\s*([-+\deE.]+)',tail)]
                    # The normal startup line says "Enabling floating point exception trapping".
                    # Match an actual standalone signal/error, never that informational line.
                    if any(t<=0 for t in temps) or re.search(r'FOAM FATAL|\bnan\b|^\s*(?:\[\d+\]\s*)?Floating point exception(?:\s|$)',tail,re.I|re.M):
                        record['health_failure']='nonpositive_temperature_or_fatal_native_log';os.killpg(child.pid,signal.SIGTERM);break
                if shutil.disk_usage(package).free<2*1024**3:
                    record['stop_reason']='disk_reserve_below_2GiB';os.killpg(child.pid,signal.SIGTERM);break
                if time.monotonic()>deadline:
                    record['stop_reason']='wall_budget';os.killpg(child.pid,signal.SIGTERM);break
            try:code=child.wait(timeout=20)
            except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);code=child.wait()
        text=log.read_text(errors='replace');record['commands'][-1].update(exit_code=code,finished_at=time.time(),sha256=hashlib.sha256(log.read_bytes()).hexdigest())
        save(receipt,record)
        if code or record['health_failure'] or record.get('stop_reason'):break
        if argv==['checkMesh'] and 'Mesh OK' not in text:
            record['stop_reason']='checkMesh_not_OK';break
    else:
        times=[float(x) for x in re.findall(r'^Time = ([-+\deE.]+)',text,re.M)]
        record['observed_time_s']=max(times) if times else None
        target=.0002 if phase=='smoke' else .05
        record['target_time_s']=target
        temperatures=[float(x) for x in re.findall(r'min\(T\):\s*([-+\deE.]+)',text)]
        if any(t<=0 for t in temperatures):record['health_failure']='nonpositive_temperature_native_log'
        record['completed']=bool(re.search(r'^End\s*$',text,re.M)) and bool(times) and max(times)>=target-1e-12 and not record['health_failure']
    record['finished_at']=time.time();save(receipt,record)
    print(json.dumps({'receipt':str(receipt),'completed':record['completed'],'health_failure':record['health_failure']}))
    return record['completed'] and not record['health_failure']


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--package',required=True,type=Path);p.add_argument('--phase',choices=['smoke','full','all'],default='all');a=p.parse_args()
    good=run(a.package.resolve(),'smoke' if a.phase=='all' else a.phase)
    if good and a.phase=='all':good=run(a.package.resolve(),'full')
    actual=a.package.resolve()/('full-case' if (a.package/'full-case').exists() else 'smoke-case')
    if actual.exists():
        subprocess.run([sys.executable,str(a.package.resolve()/'score_a05_supplement.py'),
            '--package',str(a.package.resolve()),'--case',str(actual),
            '--output',str(a.package.resolve()/'diagnostics/peak_comparison.json')],check=True)
    raise SystemExit(0 if good else 2)
