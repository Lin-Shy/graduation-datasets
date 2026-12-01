"""Bounded operator monitor: continue an incomplete A01 fine run from disk."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import time
base=Path('/home/agent/principia/benchmark-build');receipt=base/'a01-recovery-queue.json'
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
if '--worker' not in sys.argv:
    if receipt.exists():raise SystemExit('existing_monitor_refused')
    with (base/'a01-recovery-queue.log').open('xb') as log:
        child=subprocess.Popen([sys.executable,str(Path(__file__)),'--worker'],
            stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    save(receipt,{'started_utc':datetime.now(timezone.utc).isoformat(),'pid':child.pid,
        'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'resume_script_sha256':hashlib.sha256((base/'resume_author_reference.py').read_bytes()).hexdigest(),
        'dependency':'Original A01-fine must end; if complete do nothing, otherwise one7200s checkpoint continuation. No extra simultaneous CFD slot.',
        'monitor_wait_budget_s':10800,'continuation_budget_s':7200})
    print(receipt.read_text());raise SystemExit(0)
source=base/'continuation-20261022-conservative';deadline=time.monotonic()+10800
while time.monotonic()<deadline:
    original=json.loads((source/'A01-fine-run.json').read_text())
    if original.get('completed_utc'):break
    time.sleep(5)
else:raise SystemExit('monitor_wait_budget_exhausted')
status={'original_run_sha256':hashlib.sha256((source/'A01-fine-run.json').read_bytes()).hexdigest(),
    'observed_utc':datetime.now(timezone.utc).isoformat()}
if original.get('solver_completed'):
    status['action']='original_complete_no_restart_needed';save(base/'a01-recovery-monitor-result.json',status);raise SystemExit(0)
argv=[sys.executable,str(base/'resume_author_reference.py'),'--source',str(source),
    '--destination',str(base/'continuation-20261022-a01-recovery'),'--case','A01-fine','--seconds','7200']
status.update(action='saved_checkpoint_continuation',argv=argv)
save(base/'a01-recovery-monitor-result.json',status)
result=subprocess.run(['/bin/bash','-c',
    'source /data/OpenFOAM/OpenFOAM-9/etc/bashrc; source /data/OpenFOAM/blastfoam/etc/bashrc; exec "$@"','resume',*argv])
raise SystemExit(result.returncode)
