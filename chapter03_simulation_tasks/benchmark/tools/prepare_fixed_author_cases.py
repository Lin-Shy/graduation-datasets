"""Versioned conservative-source revisions of all remaining author parents."""
from pathlib import Path
import hashlib
import json
import shutil
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from tools.conservative_source import regions

jobs=[]
for number in (2,4,5,6,8,9,10):
    pid=f'B{number:02}';group='20261022-fixed-'+pid.lower()
    root=ROOT/'references/construction'/group;root.mkdir(exist_ok=True)
    for variant in ('parent','1','2'):
        name=pid+'-'+variant;case=root/name
        if not case.exists():
            old=ROOT/'references/construction/20261022-v2'
            shutil.copytree(old/name,case);record=load(old/(name+'-build.json'))
            body,method=regions(record['geometry'],record['source'])
            (case/'system/setFieldsDict').write_text('FoamFile {version 2.0; format ascii; class dictionary; object setFieldsDict;}\n'
                'defaultFieldValues (volScalarFieldValue alpha.c4 0);\nregions (\n'+body+'\n);\n')
            record['source']['volume_initialisation']=method
            record['revision']='conservative-author-source-20261022'
            record['input_files']=[{'path':p.relative_to(case).as_posix(),'sha256':sha256(p)} for p in sorted(case.rglob('*')) if p.is_file()]
            record['input_identity_sha256']=hashlib.sha256(json.dumps(record['input_files'],sort_keys=True).encode()).hexdigest()
            record['condition_id']=name+'-'+record['input_identity_sha256'][:16]
            record['initialiser_sha256']=sha256(ROOT/'tools/conservative_source.py')
            dump(root/(name+'-build.json'),record)
        jobs.append({'group':group,'case':name,'wall_seconds':3600})
    shutil.copyfile(ROOT/'tools/run_reference.py',root/'run_reference.py')
    with __import__('tarfile').open(root.parent/(group+'-input.tar.gz'),'w:gz') as archive:
        for path in root.iterdir():archive.add(path,arcname=path.name)
dump(ROOT/'references/construction/fixed-author-pool.json',{'maximum_total_cpu_jobs':8,'jobs':jobs,
    'policy':'Observe existing reference solvers before reserving worker slots. New physical-source revisions; all older inputs/results retained.'})
print('prepared',len(jobs),'full parent/variant jobs in7 separately versioned groups')
