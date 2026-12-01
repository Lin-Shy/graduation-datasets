"""Detach the reviewed B01 fine checkpoint continuation within eight CPU slots."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess
import sys
base=Path('/home/agent/principia/benchmark-build');receipt=base/'freefield-recovery-queue.json'
if receipt.exists():raise SystemExit('existing_dispatch_refused')
script=base/'resume_author_reference.py'
argv=[sys.executable,str(script),'--source',str(base/'continuation-20261022-freefield'),
    '--destination',str(base/'continuation-20261022-freefield-recovery'),'--case','B01-1-fine','--seconds','3600']
with (base/'freefield-recovery-queue.log').open('xb') as log:
    child=subprocess.Popen(['/bin/bash','-c',
        'source /data/OpenFOAM/OpenFOAM-9/etc/bashrc; source /data/OpenFOAM/blastfoam/etc/bashrc; exec "$@"','resume',*argv],
        stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
record={'started_utc':datetime.now(timezone.utc).isoformat(),'pid':child.pid,'argv':argv,
    'script_sha256':hashlib.sha256(script.read_bytes()).hexdigest(),
    'basis':'Original fine run timed out at0.492ms of0.5ms; retain checkpoint0.4ms and original absolute clock,3600s budget.'}
receipt.write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record))
