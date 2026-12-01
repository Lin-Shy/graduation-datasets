"""Detach the operator fixture monitor with explicit argv and code hashes."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib
import json
import subprocess
import sys
base=Path('/home/agent/principia/benchmark-build');receipt=base/'lifecycle-queue-dispatch.json'
if receipt.exists() or (base/'isolation-v11-lifecycle').exists():raise SystemExit('existing_fixture_dispatch_refused')
script=base/'check_sandbox_lifecycle.py';argv=[sys.executable,str(script)]
with (base/'isolation-lifecycle-queue-v3.log').open('xb') as log:
    child=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
record={'started_utc':datetime.now(timezone.utc).isoformat(),'pid':child.pid,'argv':argv,
    'script_sha256':hashlib.sha256(script.read_bytes()).hexdigest(),
    'launcher_sha256':hashlib.sha256((base/'linux_sandbox.py').read_bytes()).hexdigest(),
    'target':'isolation-v11-lifecycle','dependency':'bounded author pool must finish before full3ms fixture;1200s fixture wall budget'}
receipt.write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record))
