"""Defer dependent variants if the real parent exhausts its original budget."""
from datetime import datetime,timezone
from pathlib import Path
import argparse
import json
import os
import signal
import time

p=argparse.ArgumentParser();p.add_argument('--queue-pid',type=int,required=True);a=p.parse_args()
base=Path('/home/agent/principia/benchmark-build/continuation-20261022-historical')
record=base/'B07-parent-run.json';deadline=time.monotonic()+10800
status={'parent_record':str(record),'queue_pid':a.queue_pid,'started_utc':datetime.now(timezone.utc).isoformat(),
    'policy':'Let parent use its unchanged original budget. If it ends incomplete, defer variants pending adequate resource/restart plan. Never shorten target5ms.'}
while time.monotonic()<deadline:
    r=json.loads(record.read_text())
    if r.get('completed_utc'):
        if r.get('solver_completed'):status['result']='parent_complete_queue_continues'
        else:
            cmdline=Path('/proc')/str(a.queue_pid)/'cmdline'
            if cmdline.exists():
                cmd=cmdline.read_bytes()
                if b'run_reference.py' not in cmd or str(base).encode() not in cmd:raise SystemExit('queue_pid_identity_changed')
                os.kill(a.queue_pid,signal.SIGTERM)
            stopped=[]
            for entry in Path('/proc').glob('[0-9]*'):
                try:
                    if (entry/'cwd').resolve() in [base/'B07-1',base/'B07-2'] and (entry/'comm').read_text().strip() in {'blockMesh','setFields','checkMesh','blastFoam'}:
                        os.killpg(int(entry.name),signal.SIGTERM);stopped.append(int(entry.name))
                except (OSError,ProcessLookupError):pass
            status.update(result='variants_deferred_parent_incomplete',stopped_variant_process_groups=stopped,
                parent_actual_end_time_s=r.get('last_log_time_s'),parent_required_end_time_s=r['target_time_s'],
                evidence_policy='Existing partial fields/logs retained; no completed run or validated Gold inferred for deferred variants.')
        break
    time.sleep(1)
else:status['result']='guard_wait_budget_expired_no_job_terminated'
status['finished_utc']=datetime.now(timezone.utc).isoformat()
(base/'parent-budget-queue-guard.json').write_text(json.dumps(status,indent=2)+'\n')
