from evaluator.experimental_reference import experimental_applicability_issues,compare_reference
from evaluator.task_loader import sha256

def test_published_data_identity_strings_do_not_establish_physical_match(tmp_path):
    for tier in ('R1','R2'):
        result=compare_reference({'data_tier':tier,'condition_id':'same','sensor_id':'P1'}, {}, {},comparison_kind='gold_vs_experiment',root=tmp_path)
        assert not result['formal_scoring_eligible'] and result['metrics']=={}
        assert 'experimental_applicability_evidence_required' in result['reasons']

def test_raw_data_formal_mapping_requires_independent_hashes_and_fixed_clock(tmp_path):
    p=tmp_path/'source.txt';p.write_text('source condition sensor pressure and trigger evidence')
    files=[{'path':'source.txt','sha256':sha256(p)}]
    proof={k:{'status':'verified','definition':'explicit source definition','files':files} for k in ('physical_match','sensor_mapping','pressure_basis','time_basis')}
    ref={'data_tier':'R1','condition_id':'c','sensor_id':'p','experimental_applicability':{**proof,'condition_id':'c','sensor_id':'p'}}
    assert experimental_applicability_issues(ref,{},tmp_path)==[]
    assert 'fitted_time_alignment_forbidden' in experimental_applicability_issues(ref,{'alignment_method':'best_fit'},tmp_path)
    assert 'trigger_offset:empty_hash_manifest' in experimental_applicability_issues(ref,{'trigger_offset_s':.001},tmp_path)
    p.write_text('changed')
    assert any('hash_mismatch' in x for x in experimental_applicability_issues(ref,{},tmp_path))
