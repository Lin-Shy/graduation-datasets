"""Separate, hash-bound saved-checkpoint continuation; never overwrite a run."""
from datetime import datetime, timezone
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from native_restart_prefix import join_native_prefix

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True);p.add_argument('--destination',type=Path,required=True)
p.add_argument('--case',required=True);p.add_argument('--seconds',type=int,required=True)
p.add_argument('--wait-seconds',type=int,default=0);a=p.parse_args()
base=Path('/home/agent/principia/benchmark-build').resolve()
if not a.source.resolve().is_relative_to(base) or not a.destination.resolve().is_relative_to(base):raise SystemExit('outside_operator_root')
if a.source.resolve()==a.destination.resolve() or '/' in a.case or a.case in ('.','..'):raise SystemExit('unsafe_case')
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
deadline=time.monotonic()+a.wait_seconds
while True:
    original=json.loads((a.source/(a.case+'-run.json')).read_text())
    if original.get('completed_utc'):break
    if time.monotonic()>=deadline:raise SystemExit('original_still_running_no_change')
    time.sleep(5)
if original.get('solver_completed'):raise SystemExit('original_complete_no_restart_needed')
if a.destination.exists():raise SystemExit('existing_destination_refused')
record=json.loads((a.source/(a.case+'-build.json')).read_text())
source=a.source/a.case;times=[]
for folder in source.iterdir():
    try:t=float(folder.name)
    except ValueError:continue
    if t>0 and folder.is_dir() and all((folder/f).is_file() for f in ('p','rho','T','U','alpha.c4','rho.c4','rho.air')):times.append((t,folder))
if not times:raise SystemExit('no_complete_checkpoint')
checkpoint,folder=max(times)
if checkpoint>=record['end_time_s']:raise SystemExit('unexpected_final_checkpoint_requires_review')
a.destination.mkdir();case=a.destination/a.case;case.mkdir()
for directory in ('0','constant','system',folder.name):
    for path in sorted((source/directory).rglob('*')):
        if path.is_symlink():raise SystemExit('checkpoint_symlink_refused')
        if path.is_file():
            target=case/path.relative_to(source);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,target)
history=case/'restart_history';history.mkdir()
prior=record.get('restart')
prefix_sources=[]
if prior:
    old_checkpoint=prior['checkpoint_time_s']
    prefix_sources=[{'path':prior['previous_probe_path'],'lower_exclusive_s':None,'upper_inclusive_s':old_checkpoint},
                    {'path':prior['resumed_probe_path'],'lower_exclusive_s':old_checkpoint,'upper_inclusive_s':checkpoint}]
    joined=join_native_prefix([((source/r['path']).read_text(),r['lower_exclusive_s'],r['upper_inclusive_s']) for r in prefix_sources])
    (history/'previous-probes-p').write_text(joined)
else:
    shutil.copyfile(source/'postProcessing/probes/0/p',history/'previous-probes-p')
control=case/'system/controlDict';text=control.read_text()
if text.count('startFrom startTime;')==1:control.write_text(text.replace('startFrom startTime;','startFrom latestTime;'))
elif not (prior and text.count('startFrom latestTime;')==1):raise SystemExit('unexpected_start_mode')
record['restart']={'checkpoint_time_s':checkpoint,'checkpoint_directory':folder.name,
    'original_case':str(source),'original_run_receipt_sha256':digest(a.source/(a.case+'-run.json')),
    'original_build_sha256':digest(a.source/(a.case+'-build.json')),
    'original_physical_input_identity_sha256':prior['original_physical_input_identity_sha256'] if prior else record['input_identity_sha256'],
    'previous_probe_path':'restart_history/previous-probes-p',
    'resumed_probe_path':'postProcessing/probes/'+folder.name+'/p',
    'clock_policy':'Original samples through checkpoint; resumed samples strictly after checkpoint. No fitted shift.'}
if prefix_sources:
    record['restart']['prefix_sources']=[{**r,'sha256':digest(source/r['path'])} for r in prefix_sources]
    record['restart']['predecessor_restart']=prior
record['plan']=[['checkMesh'],['blastFoam']]
record['input_files']=[{'path':f.relative_to(case).as_posix(),'sha256':digest(f)} for f in sorted(case.rglob('*')) if f.is_file()]
record['input_identity_sha256']=hashlib.sha256(json.dumps(record['input_files'],sort_keys=True).encode()).hexdigest()
record['condition_id']=a.case+'-restart-'+record['input_identity_sha256'][:16]
save(a.destination/(a.case+'-build.json'),record);save(a.destination/(a.case+'-restart-origin.json'),original)
shutil.copyfile(Path(__file__).with_name('run_reference.py'),a.destination/'run_reference.py')
argv=[sys.executable,str(a.destination/'run_reference.py'),'--root',str(a.destination),'--seconds',str(a.seconds),'--cases',a.case]
save(a.destination/'recovery-dispatch.json',{'started_utc':datetime.now(timezone.utc).isoformat(),
    'argv':argv,'operator_script_sha256':digest(Path(__file__)),'original_target_time_s':record['end_time_s'],
    'checkpoint_time_s':checkpoint,'budget_wall_s':a.seconds})
with (a.destination/'recovery-driver.log').open('xb') as log:
    result=subprocess.run(argv,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
raise SystemExit(result.returncode)
