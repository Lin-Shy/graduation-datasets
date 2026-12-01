import copy
import pytest
from evaluator.task_loader import tasks,ROOT
from evaluator.split_audit import audit_splits


def test_exact_recommended_split_without_leakage():
    a=audit_splits();assert a['passed'] and a['counts']=={'tasks':30,'basic':20,'advanced':10,'dev':6,'test':24}


def test_experimental_label_cannot_hide_test_constructor_in_dev():
    items=tasks()
    dev=next(t for t in items if t['id']=='A04')
    target=next(t for t in items if t['id']=='B02-1')
    dev['construction_family_id']=target['source_family_id']
    assert dev['source_family_id']!=target['source_family_id']
    result=audit_splits(ROOT,items)
    assert not result['passed']
    assert any(r['field']=='source_or_construction_family' and 'A04' in r['tasks'] for r in result['leakage'])


@pytest.mark.parametrize('field,value',[('parent_case_id','B03'),('source_family_id','two-charge'),('experiment_id','shared-shot')])
def test_detects_group_leakage(field,value):
    items=copy.deepcopy(tasks());dev=next(t for t in items if t['split']=='dev');test=next(t for t in items if t['split']=='test')
    dev[field]=test[field]=value
    assert not audit_splits(ROOT,items)['passed']


def test_detects_reused_geometry_hash():
    items=tasks();items[0]['asset_hashes']=['shared'];items[1]['asset_hashes']=['shared']
    assert not audit_splits(ROOT,items)['passed']


def test_detects_duplicate_and_unknown_ids():
    items=tasks();items[0]['id']=items[1]['id'];assert 'duplicate_id' in audit_splits(ROOT,items)['errors']
