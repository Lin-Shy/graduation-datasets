"""Recheck an existing real A10 result with current evaluator; no solver runs.

Deploys to a new timestamped remote directory and preserves the old receipts.
The original case is hashed before/after and the harness mutates only its own
temporary copy. Limits: one thread, 4 GiB address space, 240 CPU seconds,
300 wall seconds, 256 MiB per created file.
"""
from pathlib import Path
from datetime import datetime, timezone
import json
import shlex
import subprocess
import sys
import tarfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,sha256


def main():
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    remote='/home/agent/principia/benchmark-build/round3-evaluator-controls-'+stamp
    output=ROOT/'docs/validation'/('round3-component-controls-'+stamp)
    output.mkdir(parents=True,exist_ok=False)
    files=sorted((ROOT/'evaluator').glob('*.py'))+[ROOT/'tools/check_real_reference_controls.py',ROOT/'references/contracts/A10.yaml']
    package=output/'input.tar'
    with tarfile.open(package,'w') as archive:
        for path in files:archive.add(path,arcname=path.relative_to(ROOT).as_posix(),recursive=False)
    receipt={'kind':'current_evaluator_on_existing_A10_no_new_solver','remote_root':remote,
             'started_utc':datetime.now(timezone.utc).isoformat(),
             'limits':{'threads':1,'address_space_gib':4,'cpu_seconds':240,'wall_seconds':300,'file_size_mib':256},
             'files':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)} for p in files],
             'package_sha256':sha256(package),'commands':[]}
    bootstrap='''import pathlib,sys,tarfile
p=pathlib.Path(sys.argv[1]);p.mkdir(parents=True,exist_ok=False)
with tarfile.open(fileobj=sys.stdin.buffer,mode='r|') as t:
 for m in t:
  target=p/m.name
  if not m.isfile() or m.issym() or m.islnk() or not target.resolve().is_relative_to(p.resolve()):raise ValueError('unsafe_member')
  target.parent.mkdir(parents=True,exist_ok=True)
  target.write_bytes(t.extractfile(m).read())
print(p)
'''
    cmd=['ssh','-o','BatchMode=yes','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',bootstrap,remote])]
    run=subprocess.run(cmd,input=package.read_bytes(),capture_output=True,timeout=60)
    (output/'deploy.stdout.log').write_bytes(run.stdout);(output/'deploy.stderr.log').write_bytes(run.stderr)
    receipt['commands'].append({'argv':cmd,'exit_code':run.returncode})
    dump(output/'receipt.json',receipt)
    run.check_returncode()
    wrapper='''from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,resource,subprocess,sys,time
root=Path(sys.argv[1]);case=Path('/home/agent/principia/benchmark-build/continuation-20261022-conservative/A10')
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 return h.hexdigest()
def manifest():return {p.relative_to(case).as_posix():digest(p) for p in sorted(case.rglob('*')) if p.is_file()}
record={'started_utc':datetime.now(timezone.utc).isoformat(),'uid':os.getuid(),'original_case':str(case),'original_case_files_before':manifest()}
record['original_run_sha256']=digest(case.parent/(case.name+'-run.json'))
def limit():
 resource.setrlimit(resource.RLIMIT_AS,(4*1024**3,4*1024**3))
 resource.setrlimit(resource.RLIMIT_CPU,(240,245))
 resource.setrlimit(resource.RLIMIT_FSIZE,(256*1024**2,256*1024**2))
argv=['/bin/bash','-c','source /data/OpenFOAM/OpenFOAM-9/etc/bashrc; source /data/OpenFOAM/blastfoam/etc/bashrc; exec "$@"','controls','/data/miniconda3/bin/python3',str(root/'tools/check_real_reference_controls.py'),'--case',str(case),'--contract',str(root/'references/contracts/A10.yaml'),'--output',str(root/'controls.json')]
record['argv']=argv;started=time.monotonic()
with (root/'controls.stdout.log').open('wb') as stdout,(root/'controls.stderr.log').open('wb') as stderr:
 try:
  p=subprocess.run(argv,cwd=root,stdout=stdout,stderr=stderr,preexec_fn=limit,timeout=300,env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1'})
  record['exit_code']=p.returncode;record['timed_out']=False
 except subprocess.TimeoutExpired:
  record['exit_code']=124;record['timed_out']=True
record['wall_seconds']=time.monotonic()-started
record['original_case_files_after']=manifest()
record['original_case_unchanged']=record['original_case_files_before']==record['original_case_files_after']
record['finished_utc']=datetime.now(timezone.utc).isoformat()
record['artifacts']=[{'path':p.name,'sha256':digest(p)} for p in sorted(root.glob('controls*')) if p.is_file()]
(root/'remote-receipt.json').write_text(json.dumps(record,indent=2)+'\\n')
print(json.dumps({k:record[k] for k in ['exit_code','timed_out','wall_seconds','original_case_unchanged']}))
'''
    cmd=['ssh','-o','BatchMode=yes','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',wrapper,remote])]
    run=subprocess.run(cmd,capture_output=True,timeout=360)
    (output/'execute.stdout.log').write_bytes(run.stdout);(output/'execute.stderr.log').write_bytes(run.stderr)
    receipt['commands'].append({'argv':cmd,'exit_code':run.returncode})
    dump(output/'receipt.json',receipt)
    run.check_returncode()
    for name in ('controls.json','controls.stdout.log','controls.stderr.log','remote-receipt.json'):
        cmd=['scp','-q','yan_yun_agent:'+remote+'/'+name,str(output/name)]
        run=subprocess.run(cmd,capture_output=True,timeout=60)
        receipt['commands'].append({'argv':cmd,'exit_code':run.returncode,'stderr':run.stderr.decode(errors='replace')})
        dump(output/'receipt.json',receipt)
        run.check_returncode()
    receipt['finished_utc']=datetime.now(timezone.utc).isoformat()
    receipt['artifacts']=[{'path':p.name,'sha256':sha256(p)} for p in sorted(output.glob('*')) if p.is_file() and p.name!='receipt.json']
    dump(output/'receipt.json',receipt)
    report=json.loads((output/'controls.json').read_text())
    remote_receipt=json.loads((output/'remote-receipt.json').read_text())
    print(json.dumps({'output':str(output),'passed':report['passed'],'passed_count':sum(x['passed'] for x in report['results'].values()),'total':len(report['results']),
                      'original_case_unchanged':remote_receipt['original_case_unchanged'],'remote_exit_code':remote_receipt['exit_code']},indent=2))
    return 0 if report['passed'] and remote_receipt['original_case_unchanged'] and remote_receipt['exit_code']==0 else 1


if __name__=='__main__':raise SystemExit(main())
