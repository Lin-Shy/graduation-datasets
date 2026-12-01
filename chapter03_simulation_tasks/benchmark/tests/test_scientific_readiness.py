from evaluator.scientific_readiness import REQUIRED, assess_scientific_readiness
from evaluator.task_loader import sha256


def test_objective_readiness_never_implies_approval(tmp_path):
    evidence=tmp_path/'proof.txt';evidence.write_text('independent test evidence')
    checks={k:{'status':'passed','files':[{'path':'proof.txt','sha256':sha256(evidence)}]} for k in REQUIRED}
    result=assess_scientific_readiness(checks,tmp_path)
    assert result['scientific_review_ready']
    assert result['objective_evidence_complete'] and result['human_review_required']
    assert result['scientific_acceptance']=='not_determined'
    assert not result['gold_validated'] and not result['ready']
    assert result['human_scientific_approval']=='pending'
    evidence.write_text('changed')
    assert not assess_scientific_readiness(checks,tmp_path)['scientific_review_ready']


def test_pending_and_truthy_strings_are_not_objective_passes(tmp_path):
    for checks in ({}, {k:{'status':'pending'} for k in REQUIRED}, {k:'passed' for k in REQUIRED}):
        result=assess_scientific_readiness(checks,tmp_path)
        assert not result['scientific_review_ready']
        assert len(result['technical_blockers'])==len(REQUIRED)


def test_claimed_approval_does_not_supply_missing_objective_checks(tmp_path):
    result=assess_scientific_readiness({'human_scientific_approval':{'status':'approved'}},tmp_path)
    assert not result['objective_evidence_complete']
    assert result['human_scientific_approval']=='pending' and not result['gold_validated']
