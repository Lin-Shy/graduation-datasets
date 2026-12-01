"""Remote, bounded two-case checkpoint recovery after original drivers exit.

Never resumes a completed solver. Retains original inputs/outputs, creates two
independent groups, and refuses low memory/disk or any existing dispatch.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import shutil
import subprocess
import sys
import time

BASE=Path('/home/agent/principia/benchmark-build')
RECEIPT=BASE/'round3-b07-queue.json'
RESULT=BASE/'round3-b07-queue-result.json'
SOURCE=BASE/'continuation-20261022-b07-recovery'

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def memory_available():
    lines=Path('/proc/meminfo').read_text().splitlines()
    return int(next(s.split()[1] for s in lines if s.startswith('MemAvailable:')))*1024

def main():
    if '--worker' not in sys.argv:
        if RECEIPT.exists():raise SystemExit('existing_round3_dispatch_refused')
        with (BASE/'round3-b07-queue.log').open('xb') as log:
            child=subprocess.Popen([sys.executable,str(Path(__file__)),'--worker'],stdin=subprocess.DEVNULL,
                stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        save(RECEIPT,{'started_utc':datetime.now(timezone.utc).isoformat(),'pid':child.pid,
            'script_sha256':digest(Path(__file__)),'resume_script_sha256':digest(BASE/'resume_author_reference.py'),
            'runner_sha256':digest(BASE/'run_reference.py'),'monitor_wait_budget_s':1800,
            'continuation_per_case_wall_budget_s':10800,'maximum_concurrent_new_solvers':2,
            'per_solver_single_CPU':True,'per_solver_address_space_bytes':3*1024**3,
            'per_file_limit_bytes':512*1024**2,'target_time_s':.005,
            'resource_preflight':{'minimum_free_disk_bytes':3*1024**3,'minimum_available_memory_bytes':3*1024**3},
            'stopping_policy':'Existing run_reference.py stops below2GiB free disk or wall/CPU budget; checkpoints remain on disk.',
            'dependency':'Both original variant receipts must have completed_utc; skip a solver_completed case; parent not resumed due nested history.'})
        print(RECEIPT.read_text());return
    deadline=time.monotonic()+1800
    while time.monotonic()<deadline:
        runs={n:json.loads((SOURCE/(n+'-run.json')).read_text()) for n in ('B07-1','B07-2')}
        if all(r.get('completed_utc') for r in runs.values()):break
        time.sleep(5)
    else:
        save(RESULT,{'status':'blocked','reason':'dependency_wait_budget_exhausted_no_new_solver'});return
    jobs=[]
    for name,r in runs.items():
        if r.get('solver_completed'):continue
        # The immutable original run must be finished before copying checkpoints.
        disk=shutil.disk_usage(BASE).free;mem=memory_available()
        if disk<3*1024**3 or mem<3*1024**3:
            save(RESULT,{'status':'blocked','reason':'resource_preflight','free_disk_bytes':disk,
                         'available_memory_bytes':mem,'already_started':jobs});return
        destination=BASE/('continuation-20261022-b07-round3-'+name[-1])
        if destination.exists():raise SystemExit('existing_destination_refused')
        argv=[sys.executable,str(BASE/'resume_author_reference.py'),'--source',str(SOURCE),
              '--destination',str(destination),'--case',name,'--seconds','10800']
        with (BASE/('round3-'+name+'-driver.log')).open('xb') as log:
            child=subprocess.Popen(['/bin/bash','-c',
                'source /data/OpenFOAM/OpenFOAM-9/etc/bashrc; source /data/OpenFOAM/blastfoam/etc/bashrc; exec "$@"',
                'resume',*argv],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        jobs.append({'case':name,'pid':child.pid,'argv':argv,'source_run_receipt_sha256':digest(SOURCE/(name+'-run.json')),
                     'preflight_free_disk_bytes':disk,'preflight_available_memory_bytes':mem})
    save(RESULT,{'status':'dispatched' if jobs else 'originals_completed_no_restart',
                 'observed_utc':datetime.now(timezone.utc).isoformat(),'jobs':jobs,
                 'completion_policy':'Dispatched is not completed; audit run receipt, native fields and full0..5ms merged probe history.'})

if __name__=='__main__':main()
