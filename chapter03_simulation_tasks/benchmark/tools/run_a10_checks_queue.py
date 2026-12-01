"""Two bounded discretisation checks after existing author pool; no threshold edits."""
from pathlib import Path
from datetime import datetime,timezone
import json
import subprocess
import sys
import tarfile
import time
base=Path('/home/agent/principia/benchmark-build');deadline=time.monotonic()+21600
while time.monotonic()<deadline:
    state=json.loads((base/'fixed-author-pool-state.json').read_text())
    if not state['active'] and not state['pending']:break
    time.sleep(5)
else:raise SystemExit('A10_check_wait_budget_exhausted')
jobs=[]
for label,name,budget in [('a10-finer','A10-finer',32400),('a10-time','A10-time-half',3600)]:
    group='20261022-'+label;root=base/('continuation-'+group)
    if root.exists():raise SystemExit('existing_sensitivity_group_refused')
    with tarfile.open(base/(group+'-input.tar.gz')) as archive:
        for member in archive.getmembers():
            path=Path(member.name)
            if path.is_absolute() or '..' in path.parts or not (member.isfile() or member.isdir()):raise SystemExit('unsafe_member')
        root.mkdir();archive.extractall(root,filter='data')
    argv=[sys.executable,str(root/'run_reference.py'),'--root',str(root),'--seconds',str(budget),'--cases',name]
    with (root/'sensitivity-driver.log').open('xb') as log:
        child=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    jobs.append({'pid':child.pid,'group':group,'case':name,'argv':argv,'budget_wall_s':budget})
(base/'a10-sensitivity-dispatch.json').write_text(json.dumps({'started_utc':datetime.now(timezone.utc).isoformat(),
    'jobs':jobs,'basis':'Actual conservative coarse/fine peak difference65.9%; further spatial and separate temporal checks, no pressure tolerance fitting.'},indent=2)+'\n')
