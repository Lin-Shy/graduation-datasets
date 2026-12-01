"""Isolate temporal sensitivity on the current conservative spatial grid."""
from pathlib import Path
import hashlib
import json
import shutil
import sys
import tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
root=ROOT/'references/construction/20261022-a10-time';root.mkdir(exist_ok=True)
case=root/'A10-time-half'
if case.exists():raise SystemExit('existing_time_check_refused')
original=ROOT/'references/construction/20261022-conservative'
shutil.copytree(original/'A10',case);record=load(original/'A10-build.json')
p=case/'system/controlDict';text=p.read_text()
if text.count('maxCo 0.5;')!=1 or text.count('maxDeltaT 1e-6;')!=1:raise ValueError('unexpected_time_control')
p.write_text(text.replace('maxCo 0.5;','maxCo 0.25;').replace('maxDeltaT 1e-6;','maxDeltaT 5e-7;'))
record['sensitivity_change']={'maximum_Courant':.25,'maximum_delta_t_s':5e-7,
    'basis':'halve temporal controls independently of mesh and source; unchanged3ms target'}
record['input_files']=[{'path':p.relative_to(case).as_posix(),'sha256':sha256(p)} for p in sorted(case.rglob('*')) if p.is_file()]
record['input_identity_sha256']=hashlib.sha256(json.dumps(record['input_files'],sort_keys=True).encode()).hexdigest()
record['condition_id']='A10-'+record['input_identity_sha256'][:16]
dump(root/'A10-time-half-build.json',record);shutil.copyfile(ROOT/'tools/run_reference.py',root/'run_reference.py')
with tarfile.open(root.parent/'20261022-a10-time-input.tar.gz','w:gz') as archive:
    for path in root.iterdir():archive.add(path,arcname=path.name)
print('separate temporal check prepared, source/grid/window unchanged')
