"""Small read-only remote snapshot including observed advance and budget ETA."""
from datetime import datetime,timezone
from pathlib import Path
import json
import os
import re
import subprocess
import shutil

root=Path('/home/agent/principia/benchmark-build');now=datetime.now(timezone.utc);rows=[]
for group in sorted(root.glob('continuation-20261022-*')):
    for path in sorted(group.glob('*-run.json')):
        r=json.loads(path.read_text());tid=path.name.removesuffix('-run.json')
        started=datetime.fromisoformat(r['started_utc']);elapsed=(now-started).total_seconds()
        last=r.get('last_log_time_s');log=group/(tid+'-logs/log.blastFoam')
        if not r.get('completed_utc') and log.exists():
            values=re.findall(r'^Time = (\S+)',log.read_text(errors='replace'),re.M)
            last=float(values[-1]) if values else None
        guard=group/'parent-budget-queue-guard.json'
        deferred=bool(guard.exists() and tid in ('B07-1','B07-2') and
            json.loads(guard.read_text()).get('result')=='variants_deferred_parent_incomplete')
        build=group/(tid+'-build.json')
        checkpoint=json.loads(build.read_text()).get('restart',{}).get('checkpoint_time_s',0.) if build.exists() else 0.
        advance=last-checkpoint if last is not None else None
        estimated=(elapsed*(r['target_time_s']-checkpoint)/advance
            if advance and advance>0 and not r.get('completed_utc') and not deferred else None)
        rows.append({'group':group.name,'case':tid,'completed':r.get('solver_completed',False),
            'queue_deferred':deferred,'deferred_evidence':str(guard) if deferred else None,
            'run_ended':bool(r.get('completed_utc')),'last_time_s':last,'target_s':r['target_time_s'],
            'elapsed_wall_s':elapsed,'budget_wall_s':r['budget_wall_seconds'],
            'restart_checkpoint_s':checkpoint,'linear_runtime_estimate_s':estimated,
            'linear_remaining_estimate_s':max(0,estimated-elapsed) if estimated is not None else None})
queues=[]
for path in Path('/proc').glob('[0-9]*/cmdline'):
    try:
        cmd=path.read_bytes().replace(b'\0',b' ').decode()
        if any(name in cmd for name in ('run_reference.py','dispatch_after.py','reference_pool.py',
                'recover_b07_queue.py','run_a10_checks_queue.py','check_sandbox_lifecycle.py','resume_author_reference.py','dispatch_a01_resume.py','queue_b10_stability.py')):
            queues.append({'pid':int(path.parent.name),'cmd':cmd})
    except (OSError,UnicodeError):pass
report={'captured_utc':now.isoformat(),'runs':rows,'queues':queues,
        'disk_free_bytes':shutil.disk_usage(root).free,
        'resource_status':subprocess.check_output(['free','-m'],text=True),
        'solver_processes':subprocess.run(['ps','-C','blastFoam','-o','pid,etime,pcpu,rss,args'],capture_output=True,text=True).stdout,
        'estimate_warning':'Average-rate projection only; detonation transients and shared CPU load can change cost.'}
(root/'continuation-progress.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'captured_utc':report['captured_utc'],'running':[r for r in rows if not r['run_ended'] and not r['queue_deferred']],
                  'completed':sum(r['completed'] for r in rows),'queues':queues},indent=2))
