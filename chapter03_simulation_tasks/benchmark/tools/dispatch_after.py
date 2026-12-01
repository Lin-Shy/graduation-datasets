"""Bounded reference queue dependency; does not add CPU oversubscription."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True)
p.add_argument('--after-pid',type=int,required=True);p.add_argument('--queue',required=True)
p.add_argument('--seconds',type=int,required=True);p.add_argument('--worker',action='store_true')
p.add_argument('cases',nargs='+');a=p.parse_args()
if not a.worker:
    receipt=a.root/('dependent-dispatch-'+a.queue+'.json')
    if receipt.exists():raise SystemExit('existing_dependency_queue_refused')
    with (a.root/('dependent-'+a.queue+'.log')).open('xb') as log:
        child=subprocess.Popen([sys.executable,__file__,*sys.argv[1:],'--worker'],
            stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    receipt.write_text(json.dumps({'pid':child.pid,'after_pid':a.after_pid,'cases':a.cases,
        'dependency_wait_limit_seconds':18000,'per_case_wall_budget_seconds':a.seconds},indent=2)+'\n')
    print(receipt.read_text());raise SystemExit(0)
deadline=time.monotonic()+18000
while (path:=Path('/proc')/str(a.after_pid)/'stat').exists():
    if path.read_text().split(') ',1)[1].startswith('Z'):break
    if time.monotonic()>deadline:raise SystemExit('dependency_wait_budget_exceeded')
    time.sleep(10)
raise SystemExit(subprocess.call([sys.executable,str(a.root/'run_reference.py'),'--root',str(a.root),
    '--seconds',str(a.seconds),'--cases',*a.cases]))
