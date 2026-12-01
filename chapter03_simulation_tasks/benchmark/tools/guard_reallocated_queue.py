"""Stop only the superseded legacy tail after its last desired case completes."""
from pathlib import Path
import json
import os
import signal
import time
base=Path('/home/agent/principia/benchmark-build/continuation-20261022-v2')
queue_pid=1682561;target=base/'B08-2-run.json';deadline=time.monotonic()+10800
while time.monotonic()<deadline:
    if target.exists() and (r:=json.loads(target.read_text())).get('completed_utc'):
        path=Path('/proc')/str(queue_pid)/'cmdline'
        if path.exists():
            cmd=path.read_bytes()
            if b'run_reference.py' not in cmd or str(base).encode() not in cmd:raise SystemExit('legacy_queue_identity_changed')
            os.kill(queue_pid,signal.SIGTERM)
        stopped=[]
        tails={base/(pid+'-'+variant) for pid in ('B09','B10') for variant in ('parent','1','2')}
        for entry in Path('/proc').glob('[0-9]*'):
            try:
                if (entry/'cwd').resolve() in tails and (entry/'comm').read_text().strip() in {'blockMesh','setFields','checkMesh','blastFoam'}:
                    os.killpg(int(entry.name),signal.SIGTERM);stopped.append(int(entry.name))
            except OSError:pass
        (base/'reallocated-tail.json').write_text(json.dumps({'after_case':'B08-2','after_case_complete':r.get('solver_completed'),
            'queue_pid':queue_pid,'stopped_superseded_process_groups':stopped,
            'reason':'B09/B10 preserved in new conservative-source groups, dispatched in bounded CFD pool. Legacy centre-selected-source tail is deferred; no incomplete run marked Gold.'},indent=2)+'\n')
        break
    time.sleep(.5)
