"""Same fine physical cells, uniform grading avoids OF9 endpoint roundoff abort."""
from pathlib import Path
import hashlib
import json
import math
import shutil
import sys
import tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
source=ROOT/'references/construction/20261022-a10-finer';target=ROOT/'references/construction/20261022-a10-finer-v2'
if target.exists():raise SystemExit('existing_finer_revision_refused')
target.mkdir();name='A10-finer';shutil.copytree(source/name,target/name);record=load(source/(name+'-build.json'))
for axis in record['geometry']['axis_boundaries_m']:
    if any(not math.isclose(b-a,.0125,rel_tol=1e-12,abs_tol=0.) for a,b in zip(axis,axis[1:])):raise ValueError('not_uniform_physical_grid')
p=target/name/'system/blockMeshDict';text=p.read_text();edits=[];start=0
while (found:=text.find('simpleGrading',start))>=0:
    left=text.index('(',found);depth=0
    for right in range(left,len(text)):
        depth+=(text[right]=='(')-(text[right]==')')
        if depth==0:break
    else:raise ValueError('unbalanced_grading')
    edits.append((left,right+1));start=right+1
if len(edits)!=19:raise ValueError('unexpected_macro_blocks')
for left,right in reversed(edits):text=text[:left]+'(1 1 1)'+text[right:]
p.write_text(text)
record['mesh_encoding_repair']={'original_input_identity_sha256':record['input_identity_sha256'],
    'failure':'OF9 lineEdge::position lambda endpoint out of range during per-cell multi-grading',
    'change':'Exactly uniform12.5mm axes require only simpleGrading(1 1 1); same19blocks/counts/vertices/solid topology',
    'physical_change':False,'source_or_time_window_change':False,'native_checkMesh_and_actual_geometry_verification_required':True}
old={r['path']:r['sha256'] for r in record['input_files']}
record['input_files']=[{'path':p.relative_to(target/name).as_posix(),'sha256':sha256(p)} for p in sorted((target/name).rglob('*')) if p.is_file()]
if [r['path'] for r in record['input_files'] if old[r['path']]!=r['sha256']]!=['system/blockMeshDict']:raise ValueError('unexpected_input_change')
record['input_identity_sha256']=hashlib.sha256(json.dumps(record['input_files'],sort_keys=True).encode()).hexdigest()
record['condition_id']='A10-'+record['input_identity_sha256'][:16];record['revision_builder_sha256']=sha256(Path(__file__))
dump(target/(name+'-build.json'),record);shutil.copyfile(ROOT/'tools/run_reference.py',target/'run_reference.py')
with tarfile.open(target.parent/'20261022-a10-finer-v2-input.tar.gz','w:gz') as archive:
    for p in target.iterdir():archive.add(p,arcname=p.name)
print('same229376 physical cells; uniform grading encoding repaired in19blocks')
