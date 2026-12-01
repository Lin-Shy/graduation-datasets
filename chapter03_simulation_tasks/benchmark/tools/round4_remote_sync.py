"""Read live state, preserve receipts, and synchronize ended operator jobs only.

No solver is dispatched. The existing exporter may create an export archive;
all previous local files are backed up before the existing sync tool runs.
"""
from pathlib import Path
from datetime import datetime, timezone
import json
import shlex
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluator.task_loader import dump, sha256

BASE = '/home/agent/principia/benchmark-build'


def main():
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out = ROOT/'references/review/round4'/('remote-'+stamp)
    out.mkdir(parents=True, exist_ok=False)
    before = subprocess.run(['git', 'status', '--short'], cwd=ROOT, capture_output=True)
    (out/'git-status-before.txt').write_bytes(before.stdout)
    ssh = subprocess.run(['ssh', '-G', 'yan_yun_agent'], capture_output=True)
    (out/'ssh-effective-config.txt').write_bytes(ssh.stdout)
    ssh.check_returncode()
    script = '''from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess,shutil,re,os
b=Path('/home/agent/principia/benchmark-build')
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 return h.hexdigest()
rows=[]
for p in sorted(b.glob('continuation-20261022-*/*-run.json')):
 r=json.loads(p.read_text());name=p.name.removesuffix('-run.json');log=p.parent/(name+'-logs/log.blastFoam')
 times=re.findall(r'^Time = (\\S+)',log.read_text(errors='replace'),re.M) if log.is_file() else []
 rows.append({'group':p.parent.name.removeprefix('continuation-'),'case':name,'run':r,
              'sha256':digest(p),'last_observed_time_s':float(times[-1]) if times else None,
              'log_sha256':digest(log) if log.is_file() else None})
processes=[]
for p in Path('/proc').glob('[0-9]*/cmdline'):
 try:
  cmd=p.read_bytes().replace(b'\\0',b' ').decode()
  if int(p.parent.name) not in (os.getpid(),os.getppid()) and any(x in cmd for x in ('blastFoam -case','run_reference.py --','resume_author_reference.py --')):
   processes.append({'pid':int(p.parent.name),'cmd':cmd})
 except (OSError,UnicodeError):pass
binary=Path('/data/OpenFOAM/blastfoam/bin/blastFoam')
print(json.dumps({'captured_utc':datetime.now(timezone.utc).isoformat(),'runs':rows,
 'processes':processes,'disk_free_bytes':shutil.disk_usage(b).free,
 'memory':subprocess.check_output(['free','-m'],text=True),
 'uname':subprocess.check_output(['uname','-a'],text=True),
 'blast_git':subprocess.check_output(['git','-C','/data/OpenFOAM/blastfoam','rev-parse','HEAD'],text=True).strip(),
 'foam_git':subprocess.check_output(['git','-C','/data/OpenFOAM/OpenFOAM-9','rev-parse','HEAD'],text=True).strip(),
 'blast_binary':{'path':str(binary),'sha256':digest(binary) if binary.is_file() else None},
 'ldd':subprocess.run(['ldd',str(binary)],capture_output=True,text=True).stdout}))
'''
    cmd = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15', 'yan_yun_agent',
           shlex.join(['/data/miniconda3/bin/python3', '-c', script])]
    result = subprocess.run(cmd, capture_output=True, timeout=90)
    (out/'inventory.stderr.log').write_bytes(result.stderr)
    result.check_returncode()
    inventory = json.loads(result.stdout)
    dump(out/'remote-inventory.json', inventory)
    changes = {}
    for row in inventory['runs']:
        path = ROOT/'references/runs'/row['group']/(row['case']+'-run.json')
        row['local_before_sha256'] = sha256(path) if path.is_file() else None
        if row['run'].get('completed_utc') and row['sha256'] != row['local_before_sha256']:
            changes.setdefault(row['group'], []).append(row['case'])
    results = []
    for group, cases in changes.items():
        local = ROOT/'references/runs'/group
        if local.exists():
            shutil.copytree(local, out/'preserved-local'/group)
        command = [sys.executable, str(ROOT/'tools/sync_reference_runs.py'), '--group', group]
        with (out/(group+'.stdout.log')).open('wb') as stdout, (out/(group+'.stderr.log')).open('wb') as stderr:
            p = subprocess.run(command, cwd=ROOT, stdout=stdout, stderr=stderr, timeout=600)
        results.append({'group':group, 'cases':cases, 'exit_code':p.returncode, 'argv':command})
        print(group, p.returncode, flush=True)
    dump(out/'sync-manifest.json', {'captured_utc':inventory['captured_utc'],
         'new_solver_computations':0, 'changed_groups':changes, 'results':results,
         'remote_inventory_sha256':sha256(out/'remote-inventory.json'),
         'previous_local_files_preserved':True})
    print(out)
    return int(any(r['exit_code'] for r in results))


if __name__ == '__main__':
    raise SystemExit(main())
