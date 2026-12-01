"""Wait for current pool; restart the parent and independently run two variants."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tarfile
import time

base=Path('/home/agent/principia/benchmark-build')
root=base/'continuation-20261022-b07-recovery'
old=base/'continuation-20261022-historical'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,r):p.write_text(json.dumps(r,indent=2)+'\n')

deadline=time.monotonic()+21600
while time.monotonic()<deadline:
    pool=json.loads((base/'fixed-author-pool-state.json').read_text())
    original=json.loads((old/'B07-parent-run.json').read_text())
    if not pool['pending'] and not pool['active'] and original.get('completed_utc'):break
    time.sleep(5)
else:raise SystemExit('recovery_wait_budget_exhausted_no_run_started')
if root.exists():raise SystemExit('existing_recovery_group_refused')
with tarfile.open(base/'20261022-b07-recovery-input.tar.gz') as archive:
    for member in archive.getmembers():
        path=Path(member.name)
        if path.is_absolute() or '..' in path.parts or not (member.isfile() or member.isdir()):raise SystemExit('unsafe_archive')
    root.mkdir();archive.extractall(root,filter='data')
jobs=['B07-1','B07-2']
if not original.get('solver_completed'):
    name='B07-parent';source=old/name;case=root/name
    times=[]
    for path in source.iterdir():
        try:t=float(path.name)
        except ValueError:continue
        if t>0 and path.is_dir() and all((path/f).is_file() for f in ('p','rho','T','U','alpha.c4','rho.c4','rho.air')):times.append((t,path))
    if not times:raise SystemExit('no_complete_checkpoint')
    checkpoint,folder=max(times)
    if checkpoint>=original['target_time_s']:raise SystemExit('unexpected_final_checkpoint_requires_review')
    # Copy only completed immutable initial fields/mesh/checkpoint, not dynamicCode links.
    for directory in ('0','constant'):
        for path in sorted((source/directory).rglob('*')):
            if path.is_symlink():raise SystemExit('checkpoint_input_symlink')
            if path.is_file():
                target=case/path.relative_to(source);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,target)
    shutil.copytree(folder,case/folder.name)
    history=case/'restart_history';history.mkdir()
    shutil.copyfile(source/'postProcessing/probes/0/p',history/'previous-probes-p')
    control=case/'system/controlDict';text=control.read_text()
    if text.count('startFrom startTime;')!=1:raise SystemExit('unexpected_start_mode')
    control.write_text(text.replace('startFrom startTime;','startFrom latestTime;'))
    record=json.loads((root/(name+'-build.json')).read_text())
    record['restart']={'checkpoint_time_s':checkpoint,'checkpoint_directory':folder.name,
        'original_case':str(source),'original_run_receipt_sha256':digest(old/(name+'-run.json')),
        'original_build_sha256':digest(old/(name+'-build.json')),
        'original_physical_input_identity_sha256':record['input_identity_sha256'],
        'previous_probe_path':'restart_history/previous-probes-p',
        'resumed_probe_path':'postProcessing/probes/'+folder.name+'/p',
        'clock_policy':'Unmodified absolute simulation clock; original data through checkpoint and resumed data strictly after checkpoint.'}
    record['plan']=[['checkMesh'],['blastFoam']]
    record['input_files']=[{'path':p.relative_to(case).as_posix(),'sha256':digest(p)} for p in sorted(case.rglob('*')) if p.is_file()]
    record['input_identity_sha256']=hashlib.sha256(json.dumps(record['input_files'],sort_keys=True).encode()).hexdigest()
    record['condition_id']='B07-parent-restart-'+record['input_identity_sha256'][:16]
    save(root/(name+'-build.json'),record);save(root/(name+'-restart-origin.json'),original)
    jobs.insert(0,name)
processes=[]
for name in jobs:
    argv=[sys.executable,str(root/'run_reference.py'),'--root',str(root),'--seconds','21600','--cases',name]
    with (root/(name+'-driver.log')).open('xb') as log:
        child=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    processes.append((child,name,argv))
save(root/'recovery-dispatch.json',{'started_utc':datetime.now(timezone.utc).isoformat(),
    'policy':'Independent full variants and saved-checkpoint parent restart. Six hours per case, three single-core jobs after bounded author pool. Target5ms unchanged.',
    'jobs':[{'pid':p.pid,'case':n,'argv':v} for p,n,v in processes]})
for child,_,_ in processes:child.wait()
save(root/'recovery-finished.json',{'finished_utc':datetime.now(timezone.utc).isoformat(),
    'driver_exit_codes':{name:p.returncode for p,name,_ in processes},
    'warning':'Actual completion must be verified in each run receipt, native fields and probes.'})
