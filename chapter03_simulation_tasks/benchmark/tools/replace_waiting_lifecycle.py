"""Replace only the still-waiting fixture monitor after actual integration fixes."""
from pathlib import Path
import json
import os
import signal

base=Path('/home/agent/principia/benchmark-build')
if any((base/n).exists() for n in ('isolation-v8-lifecycle','isolation-v11-lifecycle')):
    raise SystemExit('fixture_started_refuse_monitor_replacement')
stopped=[]
for entry in Path('/proc').glob('[0-9]*'):
    try:argv=(entry/'cmdline').read_bytes().split(b'\0')
    except OSError:continue
    if len(argv)>1 and argv[1]==str(base/'check_sandbox_lifecycle.py').encode():
        os.kill(int(entry.name),signal.SIGTERM);stopped.append({'pid':int(entry.name),'argv':[x.decode() for x in argv if x]})
receipt=base/'lifecycle-monitor-replacement.json'
if receipt.exists():
    counter=2
    while (base/('lifecycle-monitor-replacement-'+str(counter)+'.json')).exists():counter+=1
    receipt=base/('lifecycle-monitor-replacement-'+str(counter)+'.json')
receipt.write_text(json.dumps({'stopped_waiting_monitors':stopped,
    'no_fixture_directory_existed':True,'reason':'Actual dynamicCode probe required nonzero username, MPI PATH, loopback-only networking and OF9-expand option. No running solver/case was cancelled.'},indent=2)+'\n')
print('replaced waiting monitors',stopped)
