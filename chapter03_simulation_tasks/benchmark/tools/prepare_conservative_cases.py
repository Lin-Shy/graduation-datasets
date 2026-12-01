"""New revision preserving older results while correcting nominal source mass."""
from pathlib import Path
import hashlib
import json
import shutil
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from tools.build_gold_cases import build,header
from tools.conservative_source import regions
from evaluator.task_loader import dump,sha256


def prepare():
    root=ROOT/'references/construction/20261022-conservative';root.mkdir(exist_ok=True)
    for tid,fine in [('A10',False),('A10',True),('A01',False),('A01',True)]:
        name=tid+('-fine' if fine else '')
        case=root/name
        if case.exists():continue
        record=build(case,tid,fine)
        body,method=regions(record['geometry'],record['source'])
        (case/'system/setFieldsDict').write_text(header('setFieldsDict')+'defaultFieldValues (volScalarFieldValue alpha.c4 0);\nregions (\n'+body+'\n);\n')
        record['source']['volume_initialisation']=method
        record['revision']='conservative-source-20261022';record['prior_revision']='sphereToCell-centre-selection retained as diagnostic'
        record['input_files']=[{'path':p.relative_to(case).as_posix(),'sha256':sha256(p)} for p in sorted(case.rglob('*')) if p.is_file()]
        record['input_identity_sha256']=hashlib.sha256(json.dumps(record['input_files'],sort_keys=True).encode()).hexdigest()
        record['condition_id']=tid+'-'+record['input_identity_sha256'][:16]
        record['initialiser_sha256']=sha256(ROOT/'tools/conservative_source.py')
        dump(root/(name+'-build.json'),record)
    # Exact repeat of the new physical input, not a repeat of the obsolete source.
    for tid in ('A10','A01'):
        target=root/(tid+'-repeat')
        if not target.exists():
            shutil.copytree(root/tid,target);shutil.copyfile(root/(tid+'-build.json'),root/(target.name+'-build.json'))
    for name in ('run_reference.py','dispatch_reference.py'):shutil.copyfile(ROOT/'tools'/name,root/name)
    return root


if __name__=='__main__':print(prepare())
