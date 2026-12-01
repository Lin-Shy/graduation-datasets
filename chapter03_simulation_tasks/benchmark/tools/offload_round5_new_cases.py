"""Lossless relocation of ONLY this round's completed scratch CFD cases.

Precondition: sync/export completed, every local native output hash verifies.
Keep local uncompressed original bytes and an immutable remote tar. Historical
20261022 runs and construction inputs are never eligible for this operation.
"""
from pathlib import Path
import argparse,json,shlex,subprocess,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,sha256,dump
p=argparse.ArgumentParser();p.add_argument('--group',required=True);p.add_argument('--cases',nargs='+',required=True);a=p.parse_args()
if a.group not in ('20261025-basic-r5','20261025-basic-r5-v2','20261025-basic-r5-v3'):raise SystemExit('new_round_scratch_group_only')
out=ROOT/'references/runs'/a.group;archive=out/'export-completed.tar.gz'
for name in a.cases:
    if not __import__('re').fullmatch(r'B(?:02|04|05|08|09)-[12]-(?:repeat|timehalf|boundary|space)',name):raise SystemExit('unsafe_case')
    receipt=load(out/(name+'-run.json'))
    if not receipt.get('completed_utc'):raise SystemExit('not_completed')
    files=receipt.get('output_files',[])
    if not files or any(not (out/name/r['path']).is_file() or sha256(out/name/r['path'])!=r['sha256'] for r in files):raise SystemExit('local_original_hash_failure')
code='''from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,shutil,tarfile
root=Path(%r).resolve();names=%r;expected=%r
archive=root/'export-completed.tar.gz'
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
if digest(archive)!=expected:raise SystemExit('remote_export_changed')
retained=root/('retained-cases-'+expected[:20]+'.tar.gz')
if not retained.exists():os.link(archive,retained)
if digest(retained)!=expected:raise SystemExit('retained_archive_hash')
with tarfile.open(retained) as tar:
 members={m.name:m for m in tar.getmembers()}
 for name in names:
  case=root/name
  if case.resolve().parent!=root or case.is_symlink():raise SystemExit('unsafe_target')
  if not case.exists():continue
  run=json.loads((root/(name+'-run.json')).read_text())
  if not run.get('completed_utc'):raise SystemExit('active_case_refused')
  for row in run['output_files']:
   key=name+'/'+row['path']
   if key not in members or not members[key].isfile():raise SystemExit('archive_missing_native_output')
   h=hashlib.sha256()
   with tar.extractfile(members[key]) as f:
    for block in iter(lambda:f.read(1048576),b''):h.update(block)
   if h.hexdigest()!=row['sha256']:raise SystemExit('retained_native_hash_failure')
for name in names:
 case=root/name
 if case.exists():shutil.rmtree(case)
receipt={'utc':datetime.now(timezone.utc).isoformat(),'cases':names,'remote_lossless_archive':str(retained),
 'archive_sha256':expected,'local_originals_verified':True,'original_native_byte_changes':0,
 'policy':'Only new completed diagnostic scratch directories relocated; local uncompressed originals plus remote immutable archive retained.'}
path=root/('offload-'+expected[:20]+'.json');path.write_text(json.dumps(receipt,indent=2)+'\\n');print(json.dumps(receipt))
'''%('/home/agent/principia/benchmark-build/continuation-'+a.group,a.cases,sha256(archive))
r=subprocess.run(['ssh','-o','BatchMode=yes','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',code])],check=True,capture_output=True,text=True)
receipt=json.loads(r.stdout);dump(ROOT/'references/review/round5'/('offload-'+a.group+'-'+receipt['archive_sha256'][:20]+'.json'),receipt)
print(r.stdout)
