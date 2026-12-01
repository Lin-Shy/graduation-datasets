from tests.helpers import ready_fixture
from evaluator.task_loader import dump
from evaluator.scoring import reference_gate


def test_pending_review_cannot_pass_as_truthy_dict(tmp_path):
    root,t,case,evidence,c,g,e=ready_fixture(tmp_path)
    g['human_review']={'status':'pending','reviewer':None}
    dump(root/t['reference']['gold_manifest'],g)
    assert 'gold_unapproved_evidence:human_review' in reference_gate(t,root)


def test_unbacked_or_string_review_cannot_pass(tmp_path):
    root,t,case,evidence,c,g,e=ready_fixture(tmp_path)
    g['human_review']='approved'
    g['isolation']={'status':'passed','files':[]}
    dump(root/t['reference']['gold_manifest'],g)
    errors=reference_gate(t,root)
    assert 'gold_unapproved_evidence:human_review' in errors
    assert any('gold_evidence:isolation:empty_hash_manifest'==x for x in errors)
