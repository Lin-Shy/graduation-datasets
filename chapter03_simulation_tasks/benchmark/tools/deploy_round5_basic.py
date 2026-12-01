"""Deploy the new verification group without touching previous cases."""
from pathlib import Path
import argparse,shlex,subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--group',default='20261025-basic-r5-v3',choices=['20261025-basic-r5-v3','20261025-advanced-author-candidates','20261025-b03-static-diagnostic-v2','20261025-targeted-r5','20261025-thermo-r5','20261025-thermo-r5-v2','20261025-thermo-r5-v3','20261025-priority-early-physics']);p.add_argument('--defer-dispatch',action='store_true');args=p.parse_args()
GROUP=args.group;BASE='/home/agent/principia/benchmark-build'
archive=ROOT/'references/construction'/(GROUP+'-input.tar.gz')
remote=BASE+'/continuation-'+GROUP
code='''from pathlib import Path
import tarfile
base=Path(%r);target=Path(%r)
if target.exists():raise SystemExit('existing_group_refused')
with tarfile.open(base/%r) as tar:
 for m in tar.getmembers():
  p=Path(m.name)
  if p.is_absolute() or '..' in p.parts or not (m.isfile() or m.isdir()):raise SystemExit('unsafe_archive')
 target.mkdir();tar.extractall(target,filter='data')
print('deployed',str(target))
'''%(BASE,remote,archive.name)
subprocess.run(['scp','-q',str(archive),'yan_yun_agent:'+BASE+'/'],check=True)
subprocess.run(['ssh','-o','BatchMode=yes','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',code])],check=True)
if not args.defer_dispatch:
    command='source /data/OpenFOAM/OpenFOAM-9/etc/bashrc; source /data/OpenFOAM/blastfoam/etc/bashrc; '+shlex.join(['/data/miniconda3/bin/python3',remote+'/round5_remote_queue.py'])
    subprocess.run(['ssh','-o','BatchMode=yes','yan_yun_agent',command],check=True)
