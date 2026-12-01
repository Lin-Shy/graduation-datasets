"""Launch a new versioned operator fixture; never replace prior attempts."""
from datetime import datetime,timezone
from pathlib import Path
import argparse
import hashlib
import json
import re
import subprocess
import sys
p=argparse.ArgumentParser();p.add_argument('--revision',required=True);a=p.parse_args()
if not re.fullmatch(r'v[0-9]+',a.revision):raise SystemExit('unsafe_revision')
base=Path('/home/agent/principia/benchmark-build');out=base/('lifecycle-'+a.revision+'-dispatch.json')
target='isolation-'+a.revision+'-lifecycle'
if out.exists() or (base/target).exists():raise SystemExit('existing_fixture_refused')
script=base/'check_sandbox_lifecycle.py'
if target not in script.read_text():raise SystemExit('fixture_revision_does_not_match')
argv=[sys.executable,str(script),'--available-slot']
with (base/('isolation-lifecycle-'+a.revision+'.log')).open('xb') as log:
    child=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
record={'started_utc':datetime.now(timezone.utc).isoformat(),'pid':child.pid,'argv':argv,
    'script_sha256':hashlib.sha256(script.read_bytes()).hexdigest(),
    'launcher_sha256':hashlib.sha256((base/'linux_sandbox.py').read_bytes()).hexdigest(),
    'fixture_archive_sha256':hashlib.sha256((base/'isolation-A10-pristine-v12.tar.gz').read_bytes()).hexdigest(),
    'target':target,'wall_budget_s':1200,'original_target_s':.003,
    'policy':'Previous preparation/environment attempts retained. No author reference or running CFD process overwritten.'}
out.write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record))
