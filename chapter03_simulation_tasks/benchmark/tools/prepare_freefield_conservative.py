"""Preserve physical axes/source while avoiding O(block-count) mesh overhead."""
from pathlib import Path
import hashlib
import json
import shutil
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from tools.rectilinear_mesh import dictionary
from tools.conservative_source import regions
from evaluator.task_loader import load,dump,sha256

root=ROOT/'references/construction/20261022-freefield';root.mkdir(exist_ok=True)
old=ROOT/'references/construction/20261022-v2'
for name in ('B01-parent','B01-1','B01-2','B01-1-fine'):
    case=root/name
    if case.exists():continue
    shutil.copytree(old/name,case);record=load(old/(name+'-build.json'))
    (case/'system/blockMeshDict').write_text(dictionary(record['geometry']['axis_boundaries_m']))
    body,method=regions(record['geometry'],record['source'])
    (case/'system/setFieldsDict').write_text('FoamFile {version 2.0; format ascii; class dictionary; object setFieldsDict;}\n'+
        'defaultFieldValues (volScalarFieldValue alpha.c4 0);\nregions (\n'+body+'\n);\n')
    record['source']['volume_initialisation']=method
    record['mesh_construction']='one hex with per-axis per-cell multi-grading; exact intended axes retained'
    record['revision']='source-conservative-single-block-20261022'
    record['input_files']=[{'path':p.relative_to(case).as_posix(),'sha256':sha256(p)} for p in sorted(case.rglob('*')) if p.is_file()]
    record['input_identity_sha256']=hashlib.sha256(json.dumps(record['input_files'],sort_keys=True).encode()).hexdigest()
    tid=name.removesuffix('-fine');record['condition_id']=tid+'-'+record['input_identity_sha256'][:16]
    record['initialiser_sha256']=sha256(ROOT/'tools/conservative_source.py');record['mesh_constructor_sha256']=sha256(ROOT/'tools/rectilinear_mesh.py')
    dump(root/(name+'-build.json'),record)
for name in ('run_reference.py','dispatch_reference.py'):shutil.copyfile(ROOT/'tools'/name,root/name)
print(root)
