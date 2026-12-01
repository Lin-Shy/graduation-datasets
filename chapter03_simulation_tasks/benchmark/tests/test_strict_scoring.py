import copy
import pytest
from evaluator.scoring import evaluate,aggregate
from evaluator.task_loader import ROOT,task,dump,sha256
from evaluator.staging import stage,detect_private_inputs
from helpers import ready_fixture,seal


def test_positive_synthetic_fixture_and_no_experiment_is_not_zero(tmp_path):
    root,t,case,evidence,c,g,e=ready_fixture(tmp_path)
    result=evaluate(t,case,evidence,root)
    assert result['strict_pass'] is True,result
    assert all(result['stage_pass'].values())
    assert result['experiment_metrics']['status']=='not_applicable'


def test_nonready_is_not_evaluable_not_agent_failure(tmp_path):
    result=evaluate(task('A03'),tmp_path/'missing',tmp_path/'missing2')
    assert result['evaluability']=='not_evaluable' and result['strict_pass'] is None


def test_agent_missing_evidence_remains_failure_with_valid_gold(tmp_path):
    root,t,case,evidence,c,g,e=ready_fixture(tmp_path)
    (evidence/'evidence.json').unlink()
    result=evaluate(t,case,evidence,root)
    assert result['evaluability']=='ready' and result['strict_pass'] is False


@pytest.mark.parametrize('change,stage_name',[
 ('config','configuration'),('geometry','mesh'),('negative_density','physical'),
 ('nan_velocity','physical'),('bad_pressure','gold_numeric'),('short_probe','output'),
 ('wrong_probe','output'),('missing_field','output'),('short_run','execution')])
def test_negative_synthetic_controls(tmp_path,change,stage_name):
    root,t,case,evidence,c,g,e=ready_fixture(tmp_path)
    if change=='config':e['dictionary_entries']['system/controlDict:endTime']['stdout']='0.1'
    if change=='geometry':e['dictionary_entries']['system/blockMeshDict:convertToMeters']['stdout']='0.001'
    if change=='negative_density':(case/'1/rho').write_text('internalField uniform -1;')
    if change=='nan_velocity':(case/'1/U').write_text('internalField uniform (nan 0 0);')
    if change=='bad_pressure':(case/'postProcessing/probes/0/p').write_text('# Probe 0 (0 0 0)\n0 0\n0.5 4\n1 0\n')
    if change=='short_probe':(case/'postProcessing/probes/0/p').write_text('# Probe 0 (0 0 0)\n0 0\n0.5 2\n')
    if change=='wrong_probe':(case/'postProcessing/probes/0/p').write_text('# Probe 0 (1 0 0)\n0 0\n0.5 2\n1 0\n')
    if change=='missing_field':(case/'1/p').unlink()
    if change=='short_run':(evidence/'solver.log').write_text('Time = 0.1\nEnd\n')
    seal(case,evidence,e)
    result=evaluate(t,case,evidence,root)
    assert result['strict_pass'] is False,result
    assert result['stage_pass'][stage_name] is False,result


def test_post_receipt_tampering_is_rejected(tmp_path):
    root,t,case,evidence,c,g,e=ready_fixture(tmp_path)
    (case/'postProcessing/probes/0/p').write_text('success: true')
    result=evaluate(t,case,evidence,root)
    assert result['strict_pass'] is False and any('hash_mismatch' in r for r in result['failure_reasons'])


def test_reference_corruption_is_invalid_reference_not_agent_failure(tmp_path):
    root,t,case,evidence,c,g,e=ready_fixture(tmp_path)
    (root/'references/synthetic.csv').write_text('corrupt')
    result=evaluate(t,case,evidence,root)
    assert result['evaluability']=='invalid_reference' and result['strict_pass'] is None


def test_zero_reference_energy_without_fallback_is_reference_problem(tmp_path):
    root,t,case,evidence,c,g,e=ready_fixture(tmp_path)
    path=root/g['series'][0]['path']
    path.write_text('time_s,sensor_id,overpressure_pa\n0,P1,0\n0.5,P1,0\n1,P1,0\n',encoding='utf8')
    g['files'][0]['sha256']=sha256(path);t['readiness_evidence'][0]['sha256']=sha256(path)
    c['comparisons'][0]['metrics']=[]
    dump(root/t['reference']['gold_manifest'],g);dump(root/t['private_contract'],c)
    e['contract_sha256']=sha256(root/t['private_contract']);seal(case,evidence,e)
    result=evaluate(t,case,evidence,root)
    assert result['evaluability']=='invalid_reference' and result['strict_pass'] is None


def test_advanced_stages_blank_case_and_no_private_fields(tmp_path):
    root,t,case,evidence,c,g,e=ready_fixture(tmp_path)
    destination=tmp_path/'new-agent-input'
    result=stage(t,destination,root)
    assert result['advanced_case_empty']
    request=(destination/'request.json').read_text(encoding='utf8')
    assert 'gold' not in request and 'maximum' not in request and 'private_contract' not in request
    assert not detect_private_inputs(destination,root)
    with pytest.raises(ValueError,match='already_exists'):stage(t,destination,root)


def test_private_copy_detection_and_path_traversal(tmp_path):
    from evaluator.task_loader import safe_path
    root,t,case,evidence,c,g,e=ready_fixture(tmp_path)
    (case/'renamed.txt').write_bytes((root/'references/synthetic.csv').read_bytes())
    assert 'renamed.txt' in detect_private_inputs(case,root)
    with pytest.raises(ValueError):safe_path(root,'../outside')


def test_aggregation_keeps_split_protocol_denominator_and_balanced(tmp_path):
    root,t,case,evidence,c,g,e=ready_fixture(tmp_path)
    good=evaluate(t,case,evidence,root)
    # This is a synthetic aggregation control, independent of the live A01
    # split. Actual construction-family grouping is checked by split_audit.
    good['split']='dev'
    bad=copy.deepcopy(good);bad.update(task_id='B03-1',level='basic',strict_pass=False)
    unknown=copy.deepcopy(good);unknown.update(task_id='A04',evaluability='not_evaluable',strict_pass=None)
    test=copy.deepcopy(good);test.update(task_id='A02',split='test')
    result=aggregate([good,bad,unknown,test])
    dev=result['dev:docs_only']
    assert dev['evaluable']==2 and dev['submitted']==3 and dev['SSR']==.5 and dev['SSR_Balanced']==.5
    assert result['test:docs_only']['SSR']==1
    with pytest.raises(ValueError):aggregate([good,good])
