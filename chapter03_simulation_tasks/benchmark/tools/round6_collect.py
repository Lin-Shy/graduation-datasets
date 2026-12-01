"""Bounded Round6 collector: synchronize actual ended runs, never infer success."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,json,os,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.construction_queue_state import construction_queue_status
OUT=ROOT/'references/review/round6/collector';OUT.mkdir(exist_ok=True)
GROUPS=('20261027-thermo-r6','20261027-construction-r6','20261027-activation-r6','20261027-transport-r6','20261027-face-complete-r6')
def now():return datetime.now(timezone.utc).isoformat()
def invoke(script,args,stamp):
    with (OUT/(stamp+'-'+Path(script).stem+'.log')).open('wb') as f:
        r=subprocess.run([sys.executable,str(ROOT/'tools'/script),*args],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,timeout=1200)
    if r.returncode:raise RuntimeError(script+':'+str(r.returncode))
def main():
    p=argparse.ArgumentParser();p.add_argument('--once',action='store_true');p.add_argument('--seconds',type=int,default=10800);a=p.parse_args()
    if not 1<=a.seconds<=10800:raise ValueError('collector_budget_1_to10800s')
    lock=OUT/'owner.lock'
    with lock.open('x') as f:json.dump({'pid':os.getpid(),'started_utc':now(),'budget_s':a.seconds},f)
    deadline=time.monotonic()+a.seconds;failures=0
    try:
        while time.monotonic()<deadline:
            stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            try:
                invoke('round6_remote_state.py',[],stamp);state=load(ROOT/'references/review/round6/remote/latest.json')
                selected=[r for r in state['runs'] if r['group'] in GROUPS]
                for group in GROUPS:
                    ended=[r for r in selected if r['group']==group and r['ended']]
                    if any(not (ROOT/'references/runs'/group/(r['case']+'-run.json')).exists() or sha256(ROOT/'references/runs'/group/(r['case']+'-run.json'))!=r['receipt_sha256'] for r in ended):
                        invoke('sync_reference_runs.py',['--group',group],stamp)
                invoke('round6_analyze_author_candidates.py',[],stamp)
                queue=state['queues'].get('continuation-20261027-construction-r6',{})
                active=sum(not r['ended'] for r in selected);pending=len(queue.get('pending',[]))
                status=construction_queue_status(native_process_count=sum('continuation-20261027-' in r['case_directory'] for r in state['processes']),
                    pending_jobs=pending,active_jobs=active,stop_reason=queue.get('stop_new_jobs_reason'))
                snapshot={'captured_utc':state['captured_utc'],'collector_pid':os.getpid(),'active_run_receipts':active,'pending_author_jobs':pending,
                    'ended_new_round_runs':sum(r['ended'] for r in selected),'complete_declared_diagnostic_windows':sum(r['solver_completed'] for r in selected),
                    'expected_author_candidates':['A04-inspired-author-r6','A07-inspired-author-r6'],**status,
                    'solver_budgets_changed':False,'new_official_gold':0,'new_scientific_approvals':0,'agent_experiments':0}
                dump(OUT/(stamp+'.json'),snapshot);dump(OUT/'latest.json',snapshot);print(json.dumps(snapshot),flush=True);failures=0
                if a.once or status['collector_may_exit']:return 0
            except Exception as e:
                failures+=1;dump(OUT/(stamp+'-error.json'),{'error':str(e),'consecutive_failures':failures,'no_incomplete_run_promoted':True})
                print('collector_error',str(e),flush=True)
                if a.once or failures>=4:return 1
            time.sleep(45)
        dump(OUT/'budget-ended.json',{'captured_utc':now(),'reason':'collector_wall_budget_exhausted','whole_queue_completed':False,'new_official_gold':0})
        return 0
    finally:lock.unlink(missing_ok=True)
if __name__=='__main__':raise SystemExit(main())
