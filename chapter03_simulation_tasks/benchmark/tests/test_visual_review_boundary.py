from tests.test_r3_reference import r3_fixture
from evaluator.experimental_reference import compare_reference


def test_visual_confirmation_does_not_grant_scientific_approval(tmp_path):
    root,t,case,evidence,c,g,e,ref=r3_fixture(tmp_path)
    ref['digitization']['review']['status']='visual_review_user_confirmed'
    ref['digitization']['visual_review']={'status':'visual_review_user_confirmed'}
    result=compare_reference(ref,g['series'][0],c['comparisons'][0],comparison_kind='gold_vs_experiment',root=root)
    assert result['status']=='not_evaluable'
    assert 'digitization_human_review_required' in result['reasons']
    assert result['metrics']=={}
