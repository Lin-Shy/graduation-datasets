"""Pre-release split correction based on shared physical construction ancestry.

No Agent runs/scores exist. Preserve all30 IDs, Basic grouping and Dev6/Test24.
"""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import tasks,load,dump,sha256
from evaluator.split_audit import audit_splits


def reconcile():
    receipt=ROOT/'splits/construction_family_revision_20261022.json'
    if receipt.exists():return load(receipt)
    items=tasks();before=audit_splits(items=items)
    if not before['passed']:raise ValueError('existing_split_invalid_before_revision')
    family={'A01','A10'}|{f'B{i:02}-{v}' for i in (1,2,4,5,6,8,9,10) for v in (1,2)}
    prior={t['id']:{'split':t['split'],'source_family_id':t['source_family_id']} for t in items}
    for t in items:
        if t['id'] in family:
            t['previous_source_family_id']=t['source_family_id']
            t['source_family_id']='author-c4-cartesian-20261022'
            t['construction_family_id']='author-c4-cartesian-20261022'
        if t['id']=='A01':t['split']='test'
        if t['id']=='A02':t['split']='dev'
        dump(ROOT/'tasks'/t['id']/'task.yaml',t)
    for split in ('dev','test'):
        (ROOT/'splits'/f'{split}.txt').write_text('\n'.join(t['id'] for t in items if t['split']==split)+'\n')
    after=audit_splits(items=items)
    if not after['passed']:raise ValueError('revised_split_invalid:'+str(after))
    record={'date':'2026-10-22','before_mapping_sha256':before['mapping_sha256'],'after_mapping_sha256':after['mapping_sha256'],
        'previous_mapping':prior,'swaps':[{'id':'A01','from':'dev','to':'test'},{'id':'A02','from':'test','to':'dev'}],
        'shared_family_tasks':sorted(family),'reason':'Actual new inputs share the same author Cartesian C4 mother configuration. A01 inDev would cross that construction family intoTest. Group all18 together before formal evaluation.',
        'counts':after['counts'],'basic_parents_kept_grouped':True,
        'score_driven':False,'agent_runs_before_revision':0,'formal_split_frozen':False}
    dump(receipt,record)
    benchmark=load(ROOT/'benchmark.yaml');benchmark['split_changes'].append({'date':'2026-10-22',
        'evidence':'splits/construction_family_revision_20261022.json','reason':record['reason'],
        'mapping_sha256':after['mapping_sha256']})
    dump(ROOT/'benchmark.yaml',benchmark)
    return record


if __name__=='__main__':print(reconcile())
