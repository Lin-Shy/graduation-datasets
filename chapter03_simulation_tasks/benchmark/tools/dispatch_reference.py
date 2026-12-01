"""Detach an explicit operator reference queue; capture PID and exact argv."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

p=argparse.ArgumentParser();p.add_argument('--root',required=True,type=Path)
p.add_argument('--queue',required=True);p.add_argument('--seconds',type=int,default=3600)
p.add_argument('cases',nargs='+');a=p.parse_args()
argv=[sys.executable,str(a.root/'run_reference.py'),'--root',str(a.root),
      '--seconds',str(a.seconds),'--cases',*a.cases]
receipt=a.root/('dispatch-'+a.queue+'.json')
if receipt.exists():raise SystemExit('existing_dispatch_refused')
with (a.root/('queue-'+a.queue+'.log')).open('xb') as log:
    proc=subprocess.Popen(argv,cwd=a.root,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
                          start_new_session=True,close_fds=True)
record={'pid':proc.pid,'argv':argv,'case_ids':a.cases}
receipt.write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record))
