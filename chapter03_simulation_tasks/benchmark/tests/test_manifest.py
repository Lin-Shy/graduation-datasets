from evaluator.task_loader import ROOT,tasks,task,load
from evaluator.schemas import validate_task,validate_contract
from evaluator.source_audit import audit_sources
from evaluator.scoring import reference_gate


def test_all_30_candidates_are_structurally_valid_and_not_ready():
    items=tasks();assert len(items)==30
    assert all(not validate_task(t) for t in items)
    assert all(t['status']=='blocked' and reference_gate(t,ROOT) for t in items)
    for t in items:
        gold=load(ROOT/t['reference']['gold_manifest'])
        assert gold['status'] in {'pending_gold','gold_generated'}
        if gold['status']=='gold_generated':
            from evaluator.scoring import verify_files
            assert not verify_files(ROOT,gold['files'])
            audit=load(ROOT/gold['construction_run']['audit']['path'])
            assert audit['solver_completed'] and audit['engineering_checks_passed']
            assert audit['observed_time_s']>=audit['target_time_s']
            assert gold['human_review']['status']=='pending'
            assert load(ROOT/t['private_contract'])['physical_parameters_frozen'] is True


def test_source_hashes_and_pinned_tutorial_bytes():
    assert audit_sources()['passed']
    report=load(ROOT/'parent_cases/upstream_verification.json')
    assert len(report['files'])==76 and report['all_match']


def test_promoting_only_status_cannot_admit_unfrozen_task():
    t=task('A03');t['status']='ready'
    assert validate_task(t) and reference_gate(t,ROOT)
    assert validate_contract(load(ROOT/t['private_contract']))


def test_machine_readable_json_schema():
    import jsonschema
    schema=load(ROOT/'schemas/task.schema.json')
    for t in tasks():jsonschema.validate(t,schema)
