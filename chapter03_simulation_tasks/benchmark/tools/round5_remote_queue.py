"""Bounded, nonroot operator verification queue; refuses an existing dispatch."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,fcntl,json,os,re,shutil,subprocess,sys,time
ROOT=Path(__file__).resolve().parent
def save(name,value):
    temp=ROOT/(name+'.tmp');temp.write_text(json.dumps(value,indent=2)+'\n');temp.replace(ROOT/name)
def now():return datetime.now(timezone.utc).isoformat()
def worker(plan_name):
    plan=json.loads((ROOT/plan_name).read_text());pending=plan['jobs'][:];active={};done=[]
    deadline=time.monotonic()+plan['maximum_wall_seconds'];reason=None
    while pending or active:
        for pid,(proc,job) in list(active.items()):
            if proc.poll() is not None:done.append({**job,'driver_exit_code':proc.returncode});del active[pid]
        reason=None
        if time.monotonic()>deadline:reason='queue_wall_budget_exhausted'
        elif shutil.disk_usage(ROOT).free<plan['disk_reserve_bytes']+512*1024**2:reason='disk_reserve_wait_for_verified_offload'
        # Shared atomic reservation: count drivers already starting before their
        # native child exists. Independent queues cannot race for the same slot.
        with (ROOT.parent/'round5-cfd-reservations.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            parents={};names={};drivers=set()
            for entry in Path('/proc').glob('[0-9]*'):
                try:
                    pid=int(entry.name);stat=(entry/'stat').read_text().split(') ',1)[1].split()
                    if stat[0]=='Z':continue
                    parents[pid]=int(stat[1]);names[pid]=(entry/'comm').read_text().strip()
                    args=(entry/'cmdline').read_bytes().split(b'\0')
                    if names[pid].startswith('python') and any(Path(a.decode(errors='replace')).name=='run_reference.py' for a in args):drivers.add(pid)
                except (OSError,IndexError):pass
            def driven(pid):
                seen=set()
                while pid>1 and pid not in seen:
                    if pid in drivers:return True
                    seen.add(pid);pid=parents.get(pid,0)
                return False
            unknown=sum(n in {'blastFoam','blockMesh','setFields','setRefinedFields','checkMesh'} and not driven(pid) for pid,n in names.items())
            total=len(drivers)+unknown;external=max(0,total-len(active))
            available=max(0,plan['maximum_total_cpu_jobs']-total)
            if not reason:
                for _ in range(min(available,len(pending))):
                    job=pending.pop(0)
                    group=job.get('group',ROOT.name.removeprefix('continuation-'))
                    if not re.fullmatch(r'20261025-[a-z0-9-]+',group):raise RuntimeError('unsafe_job_group')
                    case_root=ROOT.parent/('continuation-'+group)
                    if not re.fullmatch(r'[AB][0-9]{2}[a-zA-Z0-9-]*',job['case']):raise RuntimeError('unsafe_case_name')
                    if (case_root/(job['case']+'-run.json')).exists():raise RuntimeError('existing_run_refused')
                    argv=[sys.executable,str(case_root/'run_reference.py'),'--root',str(case_root),'--cases',job['case'],'--seconds',str(job['wall_seconds'])]
                    proc=subprocess.Popen(argv,stdin=subprocess.DEVNULL,start_new_session=True)
                    active[proc.pid]=(proc,job)
        save('queue-state.json',{'captured_utc':now(),'active':[{'pid':pid,**j} for pid,(_,j) in active.items()],
            'external_cfd_jobs':external,'pending':pending,'completed':done,'stop_new_jobs_reason':reason,
            'free_disk_bytes':shutil.disk_usage(ROOT).free,'plan_file':plan_name,'atomic_slot_reservation':True})
        if reason=='queue_wall_budget_exhausted' and not active:break
        if not pending and not active:break
        time.sleep(3)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--worker',action='store_true');p.add_argument('--plan',default='plan.json');a=p.parse_args()
    if Path(a.plan).name!=a.plan or not a.plan.endswith('.json'):raise SystemExit('unsafe_plan')
    if os.getuid()==0:raise SystemExit('nonroot_required')
    if a.worker:worker(a.plan)
    else:
        dispatch='dispatch.json' if a.plan=='plan.json' else 'dispatch-'+Path(a.plan).stem+'.json'
        with (ROOT/dispatch).open('x') as receipt:
            with (ROOT/'queue.log').open('xb') as log:
                proc=subprocess.Popen([sys.executable,__file__,'--worker','--plan',a.plan],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            json.dump({'started_utc':now(),'pid':proc.pid,'plan':'plan.json','scope':'reference_verification_only'},receipt,indent=2)
        print((ROOT/dispatch).read_text())
