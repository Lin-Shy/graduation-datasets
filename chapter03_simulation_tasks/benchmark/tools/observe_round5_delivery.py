"""Bounded single-owner collection of ongoing construction, never Agent runs.

Remote solver budgets remain unchanged. A completed original B07-2 candidate
is registered only through its independent native-lineage checks.
"""
from pathlib import Path
from datetime import datetime,timezone
import argparse,json,subprocess,sys,time,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
GROUP='20261025-basic-r5-v3';OUT=ROOT/'references/review/round5/delivery-monitor';OUT.mkdir(exist_ok=True)
def invoke(argv,stamp,label):
    path=OUT/(stamp+'-'+label+'.log')
    with path.open('wb') as f:r=subprocess.run([sys.executable,*argv],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,timeout=1800)
    if r.returncode:raise RuntimeError(label+' exited'+str(r.returncode)+'; '+str(path))
def archived_cases():
    result=set()
    for p in (ROOT/'references/review/round5').glob('offload-'+GROUP+'-*.json'):
        d=load(p)
        if Path(d['remote_lossless_archive']).parent.name=='continuation-'+GROUP:result.update(d['cases'])
    return result
def basic_finished():
    folder=ROOT/'references/runs'/GROUP
    return {p.name.removesuffix('-run.json') for p in folder.glob('*-run.json') if load(p).get('completed_utc')}
def main():
    p=argparse.ArgumentParser();p.add_argument('--once',action='store_true');p.add_argument('--seconds',type=int,default=21600);a=p.parse_args()
    if not 1<=a.seconds<=21600:raise SystemExit('monitor_budget_1_to21600seconds')
    lock=OUT/'owner.lock'
    # Single writer for sync/offload/report. The previous basic-only observer
    # must have been explicitly stopped after confirming its idle state.
    import os
    with lock.open('x') as f:json.dump({'pid':os.getpid(),'started_utc':datetime.now(timezone.utc).isoformat()},f)
    deadline=time.monotonic()+a.seconds;previous=None;last_report=0;failures=0
    try:
        while time.monotonic()<deadline:
            stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            try:
                invoke(['tools/round5_remote_state.py','--sync-ended'],stamp,'state-and-special-sync')
                state=load(ROOT/'references/review/round5/remote/latest.json');archived=archived_cases()
                needed={r['case'] for r in state['runs'] if r['group']==GROUP and r['ended']}-archived
                if needed:
                    # Explicit inclusion also handles a case which finished
                    # during an earlier export but was not yet offloaded.
                    argv=['tools/sync_reference_runs.py','--group',GROUP]
                    for name in sorted(needed):argv+=['--include-local-case',name]
                    invoke(argv,stamp,'basic-sync')
                    archive=ROOT/'references/runs'/GROUP/'export-completed.tar.gz'
                    with tarfile.open(archive) as tar:
                        payload={m.name.split('/')[0] for m in tar if m.isfile() and '/' in m.name}
                    move=sorted((basic_finished()-archived)&payload)
                    if not needed.issubset(set(move)):raise RuntimeError('required_completed_case_absent_from_native_export')
                    invoke(['tools/offload_round5_new_cases.py','--group',GROUP,'--cases',*move],stamp,'verified-offload')
                signature=([(r['group'],r['case'],r['receipt_sha256']) for r in state['runs'] if r['ended']],sorted(basic_finished()))
                if signature!=previous or time.monotonic()-last_report>=600:
                    for label,script in [('basic-analysis','round5_analyze_basic.py'),('special-analysis','round5_analyze_special.py'),
                        ('priority-physics','round5_priority_physics.py'),('native-caloric','round5_caloric_consistency.py'),
                        ('B07-feasibility','round5_b07_live_feasibility.py'),('report','write_round5_report.py'),
                        ('experimental-mapping','round5_experimental_mapping.py'),('metric-coverage','write_data_metric_coverage.py')]:
                        argv=['tools/'+script]+(['--allow-live'] if label=='report' else [])
                        invoke(argv,stamp,label)
                    invoke(['-m','evaluator.cli','report'],stamp,'catalog-report')
                    previous=signature;last_report=time.monotonic()
                queue=state['queues'].get('continuation-'+GROUP,{})
                from evaluator.construction_queue_state import construction_queue_status
                queue_status=construction_queue_status(native_process_count=len(state['processes']),
                    pending_jobs=len(queue.get('pending',[])),active_jobs=len(queue.get('active',[])),
                    stop_reason=queue.get('stop_new_jobs_reason'))
                finished=queue_status['collector_may_exit']
                dump(OUT/'latest.json',{'captured_utc':state['captured_utc'],'active_native_processes':len(state['processes']),
                    'pending_queue_jobs':len(queue.get('pending',[])),'archived_basic_cases':sorted(archived_cases()),
                    'solver_budgets_changed':False,**queue_status,'monitor_budget_seconds':a.seconds,
                    'new_formal_science_approval':False,'agent_experiments':0})
                print(stamp,'active',len(state['processes']),'archived',len(archived_cases()),'queue_finished',finished,flush=True)
                failures=0
                if a.once:return 0
                if finished:
                    invoke(['tools/round5_environment_state.py'],stamp,'final-environment')
                    invoke(['tools/finalize_round5.py'],stamp,'final-archive')
                    return 0
            except Exception as error:
                failures+=1;dump(OUT/(stamp+'-error.json'),{'error':str(error),'consecutive_failures':failures,'no_task_success_inferred':True})
                print(stamp,'collection_error',str(error),flush=True)
                if a.once or failures>=5:return 1
            time.sleep(60)
        dump(OUT/'monitor-budget-ended.json',{'utc':datetime.now(timezone.utc).isoformat(),'reason':'collector_wall_budget_exhausted','no_incomplete_run_promoted':True})
        return 0
    finally:lock.unlink(missing_ok=True)
if __name__=='__main__':raise SystemExit(main())
