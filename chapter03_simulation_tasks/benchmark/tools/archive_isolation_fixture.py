"""Archive the completed real fixture, rejecting outward or directory links."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib
import json
import tarfile
base=Path('/home/agent/principia/benchmark-build/isolation-v14-lifecycle');case=base/'work/case'
receipt=json.loads((base/'lifecycle-receipt.json').read_text())
if not receipt['passed']:raise SystemExit('fixture_not_passed')
output=base/'fixture-completed.tar.gz';manifest=base/'fixture-files.json'
if output.exists() or manifest.exists():raise SystemExit('existing_archive_refused')
files=[]
for p in sorted(case.rglob('*')):
    if p.is_symlink() and (not p.resolve().is_relative_to(case.resolve()) or not p.resolve().is_file()):raise SystemExit('outward_fixture_link')
    if p.is_file():files.append({'path':p.relative_to(case).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size})
with tarfile.open(output,'w:gz',dereference=True) as archive:
    archive.add(case,arcname='case')
    archive.add(base/'lifecycle-receipt.json',arcname='lifecycle-receipt.json')
for row in files:
    if hashlib.sha256((case/row['path']).read_bytes()).hexdigest()!=row['sha256']:raise SystemExit('fixture_changed_during_archive')
manifest.write_text(json.dumps({'captured_utc':datetime.now(timezone.utc).isoformat(),'case_files':files,
    'receipt_sha256':hashlib.sha256((base/'lifecycle-receipt.json').read_bytes()).hexdigest(),
    'archive_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),
    'scope':'Private operator lifecycle fixture, not a public Advanced input or formal Agent experiment.'},indent=2)+'\n')
print('archived completed fixture',len(files),'files',output.stat().st_size,'bytes')
