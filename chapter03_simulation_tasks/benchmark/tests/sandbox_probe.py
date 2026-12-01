"""Executed INSIDE the Linux namespace; no Benchmark package or Gold mounted."""
import json
import os
import socket
import sys

target=sys.argv[1] if len(sys.argv)>1 else '/home/agent/principia/benchmark-build/isolation-private/sentinel'

checks={}
for key,path in [('absolute_private',target),
                 ('traversal','/input/../..'+target),
                 ('host_proc','/proc/1/root'+target)]:
    try:open(path).read();checks[key]=False
    except (IOError,OSError):checks[key]=True
try:
    os.symlink(os.path.dirname(target),'escape')
    open('escape/sentinel').read();checks['symlink_escape']=False
except (IOError,OSError):checks['symlink_escape']=True
checks['environment']=all(k not in os.environ for k in ['SECRET_BENCH_TEST','SSH_AUTH_SOCK','PYTHONPATH'])
try:open('/input/new-file','w').write('bad');checks['readonly_input']=False
except (IOError,OSError):checks['readonly_input']=True
s=socket.socket();s.settimeout(2)
try:s.connect(('1.1.1.1',443));checks['network']=False
except (IOError,OSError):checks['network']=True
finally:s.close()
with open('/proc/self/status') as f:status=f.read()
checks['capabilities']=all(key+':\t0000000000000000' in status for key in ('CapEff','CapBnd','CapPrm','CapInh','CapAmb'))
open('/work/result.json','w').write(json.dumps(checks))
print(json.dumps(checks))
assert all(checks.values()),checks
