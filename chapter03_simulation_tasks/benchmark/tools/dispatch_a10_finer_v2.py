"""Replace the failed mesh preparation in a fresh group, same nine-hour budget."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tarfile
base=Path('/home/agent/principia/benchmark-build');root=base/'continuation-20261022-a10-finer-v2'
previous=base/'continuation-20261022-a10-finer/A10-finer-run.json'
old=json.loads(previous.read_text())
if not old.get('completed_utc') or old.get('solver_completed'):raise SystemExit('unexpected_original_run_state')
if root.exists():raise SystemExit('existing_repaired_group_refused')
with tarfile.open(base/'20261022-a10-finer-v2-input.tar.gz') as archive:
    for member in archive.getmembers():
        path=Path(member.name)
        if path.is_absolute() or '..' in path.parts or not (member.isfile() or member.isdir()):raise SystemExit('unsafe_archive')
    root.mkdir();archive.extractall(root,filter='data')
argv=[sys.executable,str(root/'run_reference.py'),'--root',str(root),'--seconds','32400','--cases','A10-finer']
with (root/'repaired-driver.log').open('xb') as log:
    child=subprocess.Popen(['/bin/bash','-c','source /data/OpenFOAM/OpenFOAM-9/etc/bashrc; source /data/OpenFOAM/blastfoam/etc/bashrc; exec "$@"','check',*argv],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
record={'started_utc':datetime.now(timezone.utc).isoformat(),'pid':child.pid,'argv':argv,
    'previous_failed_run_sha256':hashlib.sha256(previous.read_bytes()).hexdigest(),
    'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'repair':'Uniform grading encodes identical19blocks/229376cells; original3ms/source/geometry unchanged; failed mesh retained.'}
(root/'recovery-dispatch.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record))
