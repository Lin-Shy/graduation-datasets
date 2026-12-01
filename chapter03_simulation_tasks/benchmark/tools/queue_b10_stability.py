"""Wait for bounded pool completion, then run one independent numerical check."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tarfile
import time
base=Path('/home/agent/principia/benchmark-build');out=base/'b10-stability-queue.json'
if '--worker' not in sys.argv:
    if out.exists():raise SystemExit('existing_queue_refused')
    with (base/'b10-stability-queue.log').open('xb') as log:
        child=subprocess.Popen([sys.executable,str(Path(__file__)),'--worker'],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    out.write_text(json.dumps({'started_utc':datetime.now(timezone.utc).isoformat(),'pid':child.pid,
        'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'basis':'One-factor Minmod diagnostic after author pool,1CPU/7200s,unchanged3ms. Maximum post-pool CFD allocation8 including all other queues.'},indent=2)+'\n')
    print(out.read_text());raise SystemExit(0)
deadline=time.monotonic()+10800
while time.monotonic()<deadline:
    state=json.loads((base/'fixed-author-pool-state.json').read_text())
    if not state['active'] and not state['pending']:break
    time.sleep(5)
else:raise SystemExit('wait_budget_exhausted')
root=base/'continuation-20261022-b10-stability'
if root.exists():raise SystemExit('existing_case_refused')
with tarfile.open(base/'20261022-b10-stability-input.tar.gz') as archive:
    for member in archive.getmembers():
        path=Path(member.name)
        if path.is_absolute() or '..' in path.parts or not (member.isfile() or member.isdir()):raise SystemExit('unsafe_archive')
    root.mkdir();archive.extractall(root,filter='data')
argv=[sys.executable,str(root/'run_reference.py'),'--root',str(root),'--seconds','7200','--cases','B10-1-minmod']
with (root/'stability-driver.log').open('xb') as log:
    result=subprocess.run(['/bin/bash','-c','source /data/OpenFOAM/OpenFOAM-9/etc/bashrc; source /data/OpenFOAM/blastfoam/etc/bashrc; exec "$@"','check',*argv],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
raise SystemExit(result.returncode)
