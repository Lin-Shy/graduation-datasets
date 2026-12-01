"""Retry pristine input preparation in a new directory; retain failed v11."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib
import json
import subprocess
import sys
base=Path('/home/agent/principia/benchmark-build');out=base/'lifecycle-v12-dispatch.json'
if out.exists() or (base/'isolation-v12-lifecycle').exists():raise SystemExit('existing_fixture_refused')
script=base/'check_sandbox_lifecycle.py';argv=[sys.executable,str(script),'--available-slot']
with (base/'isolation-lifecycle-v12.log').open('xb') as log:
    child=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
record={'started_utc':datetime.now(timezone.utc).isoformat(),'pid':child.pid,'argv':argv,
    'script_sha256':hashlib.sha256(script.read_bytes()).hexdigest(),
    'launcher_sha256':hashlib.sha256((base/'linux_sandbox.py').read_bytes()).hexdigest(),
    'fixture_archive_sha256':hashlib.sha256((base/'isolation-A10-pristine-v12.tar.gz').read_bytes()).hexdigest(),
    'prior_preparation_failure':'isolation-lifecycle-available-slot.log; no sandbox/solver had launched; v11 retained',
    'target':'isolation-v12-lifecycle','wall_budget_s':1200,'original_target_s':.003}
out.write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record))
