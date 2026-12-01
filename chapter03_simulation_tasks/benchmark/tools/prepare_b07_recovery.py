"""Preserve pristine historical inputs for separately budgeted recovery runs."""
from pathlib import Path
import shutil
import tarfile
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,sha256

source=ROOT/'references/construction/20261022-historical'
target=ROOT/'references/construction/20261022-b07-recovery'
target.mkdir(exist_ok=True)
for name in ('B07-parent','B07-1','B07-2'):
    if not (target/name).exists():
        shutil.copytree(source/name,target/name)
        shutil.copyfile(source/(name+'-build.json'),target/(name+'-build.json'))
    for row in load(target/(name+'-build.json'))['input_files']:
        if sha256(target/name/row['path'])!=row['sha256']:raise ValueError('pristine_input_changed')
shutil.copyfile(ROOT/'tools/run_reference.py',target/'run_reference.py')
with tarfile.open(target.parent/'20261022-b07-recovery-input.tar.gz','w:gz') as archive:
    for path in target.iterdir():archive.add(path,arcname=path.name)
print('prepared immutable B07 recovery inputs; no solver or end-time changes')
