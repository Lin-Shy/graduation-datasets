"""Bounded operator CFD process pool, counting pre-existing solver processes."""
from datetime import datetime,timezone
from pathlib import Path
import argparse
import json
import subprocess
import sys
import time

base=Path('/home/agent/principia/benchmark-build')
p=argparse.ArgumentParser();p.add_argument('--worker',action='store_true');a=p.parse_args()
receipt=base/'fixed-author-pool-dispatch.json'
if not a.worker:
    if receipt.exists():raise SystemExit('existing_pool_dispatch_refused')
    with (base/'fixed-author-pool.log').open('xb') as log:
        child=subprocess.Popen([sys.executable,__file__,'--worker'],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    receipt.write_text(json.dumps({'pid':child.pid,'argv':[sys.executable,__file__,'--worker'],
        'plan':'fixed-author-pool.json','maximum_total_active_CFD_jobs':8,'started_utc':datetime.now(timezone.utc).isoformat()},indent=2)+'\n')
    print(receipt.read_text());raise SystemExit(0)
plan=json.loads((base/'fixed-author-pool.json').read_text());pending=plan['jobs'][:];active={};completed=[]
deadline=time.monotonic()+21600
while (pending or active) and time.monotonic()<deadline:
    for pid,(proc,job) in list(active.items()):
        if proc.poll() is not None:
            completed.append({**job,'driver_exit_code':proc.returncode});del active[pid]
    parents={};names={}
    for entry in Path('/proc').glob('[0-9]*'):
        try:
            stat=(entry/'stat').read_text().split(') ',1)[1].split()
            parents[int(entry.name)]=int(stat[1]);names[int(entry.name)]=(entry/'comm').read_text().strip()
        except OSError:pass
    def own(pid):
        seen=set()
        while pid>1 and pid not in seen:
            if pid in active:return True
            seen.add(pid);pid=parents.get(pid,0)
        return False
    external=sum(name in {'blastFoam','blockMesh','setFields','setRefinedFields','checkMesh'} and not own(pid) for pid,name in names.items())
    available=max(0,plan['maximum_total_cpu_jobs']-external-len(active))
    for _ in range(min(available,len(pending))):
        job=pending.pop(0);root=base/('continuation-'+job['group'])
        if (root/(job['case']+'-run.json')).exists():raise SystemExit('pool_case_already_started')
        argv=[sys.executable,str(root/'run_reference.py'),'--root',str(root),'--seconds',str(job['wall_seconds']),'--cases',job['case']]
        proc=subprocess.Popen(argv,stdin=subprocess.DEVNULL,start_new_session=True)
        active[proc.pid]=(proc,job)
    status={'captured_utc':datetime.now(timezone.utc).isoformat(),'external_CFD_jobs':external,
        'active':[{'pid':pid,**job} for pid,(_,job) in active.items()],'pending':pending,'completed':completed}
    temp=base/'fixed-author-pool-state.tmp';temp.write_text(json.dumps(status,indent=2)+'\n');temp.replace(base/'fixed-author-pool-state.json')
    time.sleep(3)
if active:raise SystemExit('pool_monitor_budget_ended_active_jobs_preserved')
