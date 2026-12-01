"""Use an idle CPU slot; replace only the waiting monitor, retain old receipts."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
base=Path('/home/agent/principia/benchmark-build');out=base/'lifecycle-available-slot-dispatch.json'
if out.exists() or (base/'isolation-v11-lifecycle').exists():raise SystemExit('existing_dispatch_or_fixture_refused')
state=json.loads((base/'fixed-author-pool-state.json').read_text())
if state['pending']:raise SystemExit('pending_author_jobs_no_reschedule')
oldpath=base/'lifecycle-queue-dispatch.json';old=json.loads(oldpath.read_text());pid=old['pid']
argv=(Path('/proc')/str(pid)/'cmdline').read_bytes().split(b'\0')
if len(argv)<2 or argv[1]!=str(base/'check_sandbox_lifecycle.py').encode():raise SystemExit('monitor_identity_changed')
os.kill(pid,signal.SIGTERM)
for _ in range(50):
    if not (Path('/proc')/str(pid)).exists():break
    time.sleep(.1)
if (base/'isolation-v11-lifecycle').exists():raise SystemExit('fixture_started_do_not_duplicate')
script=base/'check_sandbox_lifecycle.py';command=[sys.executable,str(script),'--available-slot']
with (base/'isolation-lifecycle-available-slot.log').open('xb') as log:
    child=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
record={'started_utc':datetime.now(timezone.utc).isoformat(),'pid':child.pid,'argv':command,
    'script_sha256':hashlib.sha256(script.read_bytes()).hexdigest(),
    'launcher_sha256':hashlib.sha256((base/'linux_sandbox.py').read_bytes()).hexdigest(),
    'previous_waiting_monitor_pid':pid,'previous_dispatch_sha256':hashlib.sha256(oldpath.read_bytes()).hexdigest(),
    'previous_script_archive':'references/construction/isolation-lifecycle-queued-v3.py',
    'no_running_solver_cancelled':True,'policy':'No pending author jobs; start fixture when native CFD count<7, within8 CPUs. Other post-pool queues unchanged.'}
out.write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record))
