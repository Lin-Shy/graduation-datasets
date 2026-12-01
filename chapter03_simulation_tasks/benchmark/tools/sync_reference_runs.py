"""Fetch complete operator runs, reject archive links/traversal, audit outputs."""
import argparse
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from tools.audit_reference_runs import audit
from evaluator.task_loader import load,sha256

p=argparse.ArgumentParser();p.add_argument('--host',default='yan_yun_agent')
p.add_argument('--group',required=True)
p.add_argument('--include-local-case',action='append',default=[],help='Re-export a named already-local completed case for verified archive relocation.')
a=p.parse_args()
if any(not __import__('re').fullmatch(r'[AB][0-9]{2}[a-zA-Z0-9-]*',name) for name in a.include_local_case):raise SystemExit('invalid_included_case')
if not __import__('re').fullmatch(r'2026[0-9]{4}-[a-z0-9-]+',a.group):raise SystemExit('invalid_group')
remote='/home/agent/principia/benchmark-build/continuation-'+a.group
subprocess.run(['scp','-q',str(ROOT/'tools/export_reference_runs.py'),a.host+':/home/agent/principia/benchmark-build/'],check=True)
out=ROOT/'references/runs'/a.group;out.mkdir(parents=True,exist_ok=True)
exclude=[]
for row in out.glob('*-run.json'):
    receipt=load(row);case=out/row.name.removesuffix('-run.json')
    files=receipt.get('output_files',[])
    if case.name not in a.include_local_case and files and all((case/x['path']).is_file() and sha256(case/x['path'])==x['sha256'] for x in files):
        exclude+=['--exclude-case',case.name]
cmd=shlex.join(['/data/miniconda3/bin/python3','/home/agent/principia/benchmark-build/export_reference_runs.py','--root',remote,*exclude])
subprocess.run(['ssh','-o','BatchMode=yes',a.host,cmd],check=True)
archive=out/'export-completed.tar.gz'
subprocess.run(['scp','-q',a.host+':'+remote+'/export-completed.tar.gz',str(archive)],check=True)
with tarfile.open(archive) as t:
    for m in t.getmembers():
        rel=Path(m.name)
        if rel.is_absolute() or '..' in rel.parts or m.issym() or m.islnk() or not (m.isfile() or m.isdir()):
            raise ValueError('unsafe_export_member:'+m.name)
        if not (out/rel).resolve().is_relative_to(out.resolve()):raise ValueError('export_escape')
    t.extractall(out,filter='data')
for r in sorted(out.glob('*-run.json')):
    result=audit(out/r.name.removesuffix('-run.json'))
    print(result['case'],result['engineering_checks_passed'],result['errors'],flush=True)
