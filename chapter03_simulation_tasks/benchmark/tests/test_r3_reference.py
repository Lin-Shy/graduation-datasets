"""Synthetic metadata controls only; these fixtures are not human approvals."""
import json
import pytest

from evaluator.experimental_reference import compare_reference, main, reference_issues, load_series
from evaluator.experimental_metrics import compare_history
from evaluator.scoring import evaluate
from evaluator.task_loader import dump, sha256
from helpers import ready_fixture, seal
from applicability_fixture import qualify


def r3_fixture(tmp_path):
    root,t,case,evidence,c,g,e=ready_fixture(tmp_path)
    reference={**g['series'][0], 'data_tier':'R3'}
    records=[]
    for role in ('source_image','calibration','picked_points','digitized_csv','review','physical_match','time_basis','pressure_basis','limits','overlay'):
        if role=='digitized_csv':path=root/reference['path']
        else:
            path=root/('synthetic-'+role+'.txt')
            path.write_text('SYNTHETIC TEST CONTROL; NOT A REAL EXPERIMENT OR APPROVAL\n'+role,encoding='utf8')
        records.append({'path':path.relative_to(root).as_posix(),'sha256':sha256(path),'role':role})
    by_role={row['role']:row for row in records}
    reference['digitization']={
        'quality_status':'high_confidence',
        'review':{'status':'approved','reviewer':'SYNTHETIC UNIT TEST ONLY',
                  'reviewed_curve_sha256':by_role['digitized_csv']['sha256'],'files':[by_role['review']]},
        'provenance':[by_role[x] for x in ('source_image','calibration','picked_points','digitized_csv')],
        'overlay':by_role['overlay'],
        'physical_match':{'status':'verified','condition_id':reference['condition_id'],'sensor_id':reference['sensor_id'],'evidence':[by_role['physical_match']]},
        'time_basis':{'status':'verified','definition':'SYNTHETIC zero','evidence':[by_role['time_basis']]},
        'pressure_basis':{'status':'verified','definition':'SYNTHETIC gauge static','evidence':[by_role['pressure_basis']]},
        'uncertainty':{'status':'within_predeclared_limits','pressure_abs_pa':.01,'time_abs_s':.001,
                       'maximum_pressure_abs_pa':.1,'maximum_time_abs_s':.01,'limits_evidence':[by_role['limits']]}}
    return root,t,case,evidence,c,g,e,reference


def test_qualified_r3_comparison_retains_tier_and_direction(tmp_path):
    root,t,case,evidence,c,g,e,ref=r3_fixture(tmp_path)
    result=compare_reference(ref,g['series'][0],c['comparisons'][0],comparison_kind='gold_vs_experiment',root=root)
    assert result['status']=='ok' and result['formal_scoring_eligible']
    assert result['comparison_kind']=='gold_vs_experiment' and result['data_tier']=='R3'
    assert result['peak_ape_percent']['value']==0.
    assert result['digitization_uncertainty']['pressure_abs_pa']==.01


@pytest.mark.parametrize('field,value,reason',[
    ('quality_status','low_confidence','digitization_quality_ineligible'),
    ('quality_status','not_extractable','digitization_quality_ineligible'),
    ('review',{'status':'pending'},'digitization_human_review_required'),
    ('physical_match',{'status':'unverified'},'unverified_physical_match'),
    ('time_basis',{'status':'unknown'},'unverified_time_basis'),
    ('pressure_basis',{'status':'unknown'},'unverified_pressure_basis'),
    ('uncertainty',{'status':'pending'},'digitization_uncertainty_not_qualified'),
    ('provenance',None,'empty_hash_manifest'),
])
def test_unqualified_r3_never_emits_formal_error_score(tmp_path,field,value,reason):
    root,t,case,evidence,c,g,e,ref=r3_fixture(tmp_path)
    ref['digitization'][field]=value
    result=compare_reference(ref,g['series'][0],c['comparisons'][0],comparison_kind='gold_vs_experiment',root=root)
    assert result['status']=='not_evaluable' and not result['formal_scoring_eligible'] and result['metrics']=={}
    assert any(reason in x for x in result['reasons'])


def test_r3_cannot_be_relabelled_raw_experiment(tmp_path):
    root,t,case,evidence,c,g,e,ref=r3_fixture(tmp_path)
    ref['data_tier']='R1'
    result=compare_reference(ref,g['series'][0],c['comparisons'][0],comparison_kind='gold_vs_experiment',root=root)
    assert 'digitized_reference_must_be_R3' in result['reasons']


@pytest.mark.parametrize('change,reason',[
    ('file','hash_mismatch'),('review','review_not_bound_to_digitized_curve'),
    ('identity','physical_match_identity'),('uncertainty','digitization_uncertainty_exceeds_limit'),
    ('gap','unobserved_curve_segment_in_comparison_window'),('fitted','fitted_time_alignment_forbidden'),
    ('offset','empty_hash_manifest')])
def test_r3_detects_tamper_identity_uncertainty_gaps_and_fitted_alignment(tmp_path,change,reason):
    root,t,case,evidence,c,g,e,ref=r3_fixture(tmp_path)
    if change=='file':(root/ref['path']).write_text('altered')
    if change=='review':ref['digitization']['review']['reviewed_curve_sha256']='0'*64
    if change=='identity':ref['digitization']['physical_match']['sensor_id']='P2'
    if change=='uncertainty':ref['digitization']['uncertainty']['time_abs_s']=.1
    if change=='gap':ref['digitization']['excluded_intervals_s']=[[.1,.2]]
    if change=='fitted':c['comparisons'][0]['alignment_method']='best_shift'
    if change=='offset':c['comparisons'][0]['trigger_offset_s']=.1
    result=compare_reference(ref,g['series'][0],c['comparisons'][0],comparison_kind='gold_vs_experiment',root=root)
    assert result['status']=='not_evaluable'
    assert any(reason in x for x in result['reasons'])


def test_direct_history_api_also_blocks_unreviewed_r3(tmp_path):
    root,t,case,evidence,c,g,e,ref=r3_fixture(tmp_path)
    ref['digitization']['review']['status']='pending'
    with pytest.raises(ValueError,match='human_review_required'):
        compare_history(ref,ref,c['comparisons'][0],comparison_kind='gold_vs_experiment',root=root)


def test_experiment_and_numerical_directions_cannot_be_confused(tmp_path):
    root,t,case,evidence,c,g,e,ref=r3_fixture(tmp_path)
    issues=reference_issues(ref,comparison_kind='agent_vs_gold',root=root)
    assert 'agent_vs_gold_requires_R0' in issues
    ref={'data_tier':'R0'}
    assert 'experimental_comparison_requires_R1_R2_or_R3' in reference_issues(ref,comparison_kind='gold_vs_experiment')


def test_standalone_cli_needs_no_agent_or_ready_task(tmp_path,capsys):
    root,t,case,evidence,c,g,e,ref=r3_fixture(tmp_path)
    for name,data in [('r',ref),('p',g['series'][0]),('c',c['comparisons'][0])]:dump(root/(name+'.json'),data)
    output=root/'output.json'
    assert main(['--root',str(root),'--reference',str(root/'r.json'),'--prediction',str(root/'p.json'),
                 '--contract',str(root/'c.json'),'--comparison-kind','gold_vs_experiment','--output',str(output)])==0
    assert json.loads(output.read_text())['comparison_kind']=='gold_vs_experiment'
    assert 'gold_vs_experiment' in capsys.readouterr().out


@pytest.mark.parametrize('failure',['solver','evidence'])
def test_gold_experiment_error_survives_agent_failure(tmp_path,failure):
    root,t,case,evidence,c,g,e,ref=r3_fixture(tmp_path)
    g['experiments']=[{'reference_id':'synthetic-r3','series':ref,'contract':c['comparisons'][0]}]
    dump(root/t['reference']['gold_manifest'],g)
    if failure=='solver':
        (evidence/'solver.log').write_text('Time = 0.1\nEnd\n');seal(case,evidence,e)
    else:(evidence/'evidence.json').unlink()
    result=evaluate(t,case,evidence,root)
    assert not result['strict_pass']
    metrics=result['experiment_metrics']['synthetic-r3']
    assert metrics['gold_vs_experiment']['peak_ape_percent']['value']==0.
    assert metrics['agent_vs_experiment']['status']=='missing_due_to_agent_failure'
    assert result['experiment_summary']['gold_vs_experiment']['status']=='ok'
    assert result['experiment_summary']['agent_vs_experiment']['status']=='not_evaluable'


def test_two_experimental_references_for_one_sensor_are_preserved(tmp_path):
    root,t,case,evidence,c,g,e,ref=r3_fixture(tmp_path)
    r2=qualify(root,{**g['series'][0],'data_tier':'R2','observations':[{'quantity':'peak_overpressure','value':2.,'unit':'Pa'}]})
    g['experiments']=[{'form':'published_scalar_table','reference':r2,'sensor_id':'P1','contract':c['comparisons'][0]},
                      {'series':ref,'contract':c['comparisons'][0]}]
    dump(root/t['reference']['gold_manifest'],g)
    result=evaluate(t,case,evidence,root)
    assert len(result['experiment_metrics'])==2
    assert result['experiment_summary']['gold_vs_experiment']['total_references']==2
    assert result['experiment_summary']['gold_vs_experiment']['total_sensors']==1
    scalar=result['experiment_summary']['gold_vs_experiment']['peak_ape_or_mape_percent']
    assert scalar['reference_ids']=={'P1':'P1'} and scalar['total_sensors']==1


def test_reference_selection_uses_data_tier_even_if_R3_error_is_smaller(tmp_path):
    root,t,case,evidence,c,g,e,ref=r3_fixture(tmp_path)
    r2=qualify(root,{**g['series'][0],'data_tier':'R2','observations':[{'quantity':'peak_overpressure','value':4.,'unit':'Pa'}]})
    g['experiments']=[{'reference_id':'table','form':'published_scalar_table','reference':r2,'sensor_id':'P1','contract':c['comparisons'][0]},
                      {'reference_id':'figure','series':ref,'contract':c['comparisons'][0]}]
    dump(root/t['reference']['gold_manifest'],g)
    result=evaluate(t,case,evidence,root)
    scalar=result['experiment_summary']['gold_vs_experiment']['peak_ape_or_mape_percent']
    assert scalar['reference_ids']=={'P1':'table'} and scalar['value']==50.


def test_equal_tier_replicates_require_explicit_aggregation(tmp_path):
    root,t,case,evidence,c,g,e,ref=r3_fixture(tmp_path)
    g['experiments']=[{'reference_id':str(i),'series':ref,'contract':c['comparisons'][0]} for i in range(2)]
    dump(root/t['reference']['gold_manifest'],g)
    result=evaluate(t,case,evidence,root)
    scalar=result['experiment_summary']['gold_vs_experiment']['peak_ape_or_mape_percent']
    assert scalar['value'] is None and scalar['ambiguous_sensors']==['P1']


def test_inline_values_cannot_replace_hashed_R3_samples(tmp_path):
    root,t,case,evidence,c,g,e,ref=r3_fixture(tmp_path)
    ref['time_s']=[0,.5,1]
    ref['overpressure_pa']=[0,200,0]
    result=compare_reference(ref,g['series'][0],c['comparisons'][0],comparison_kind='gold_vs_experiment',root=root)
    assert any('inline_samples_differ' in reason for reason in result['reasons'])


def test_R3_scalar_observations_must_match_hashed_scalar_CSV(tmp_path):
    root,t,case,evidence,c,g,e,ref=r3_fixture(tmp_path)
    path=root/ref['path']
    path.write_text('sensor_id,quantity,value,unit\nP1,peak_overpressure,2,Pa\n',encoding='utf8')
    record=next(row for row in ref['digitization']['provenance'] if row['role']=='digitized_csv')
    record['sha256']=sha256(path)
    ref['digitization']['review']['reviewed_curve_sha256']=record['sha256']
    ref['observations']=[{'quantity':'peak_overpressure','value':2.,'unit':'Pa'}]
    # Prediction uses inline solver output so it is independent of scalar CSV.
    prediction={**g['series'][0],'time_s':[0,.5,1],'overpressure_pa':[0,2,0]}
    del prediction['path']
    result=compare_reference(ref,prediction,c['comparisons'][0],comparison_kind='gold_vs_experiment',root=root)
    assert result['status']=='ok' and result['metrics']['peak_overpressure_error']['value']==0.
    ref['observations'][0]['value']=3.
    result=compare_reference(ref,prediction,c['comparisons'][0],comparison_kind='gold_vs_experiment',root=root)
    assert any('inline_observations_differ' in reason for reason in result['reasons'])


def test_missing_reference_has_structured_non_score():
    result=compare_reference(None,{}, {},comparison_kind='gold_vs_experiment')
    assert result['status']=='not_evaluable' and result['metrics']=={}


@pytest.mark.parametrize('columns',[
    'time,pressure,time_unit,pressure_unit,sensor_id\n0,0,s,Pa,P1\n0.5,2,s,Pa,P1\n1,0,s,Pa,P1\n',
    'time_s,overpressure_pa,time,pressure,time_unit,pressure_unit,sensor_id\n0,0,0,0,s,Pa,P1\n0.5,2,0.5,2,s,Pa,P1\n1,0,1,0,s,Pa,P1\n'])
def test_csv_unit_labelled_aliases_are_supported(tmp_path,columns):
    root,t,case,evidence,c,g,e,ref=r3_fixture(tmp_path)
    path=root/ref['path'];path.write_text(columns,encoding='utf8')
    loaded=load_series(root,ref)
    assert loaded['time_s']==[0,.5,1] and loaded['overpressure_pa']==[0,2,0]


@pytest.mark.parametrize('columns,reason',[
    ('time_s,overpressure_pa,time,pressure,time_unit,pressure_unit,sensor_id\n0,0,0,0,s,Pa,P1\n1,2,1,3,s,Pa,P1\n','inconsistent_csv_alias:pressure'),
    ('time,pressure,time_unit,pressure_unit,sensor_id\n0,0,ms,Pa,P1\n1,2,ms,Pa,P1\n','units_must_be_explicit_SI'),
    ('time,pressure,sensor_id\n0,0,P1\n1,2,P1\n','units_must_be_explicit_SI')])
def test_alias_disagreement_and_unconverted_units_rejected(tmp_path,columns,reason):
    root,t,case,evidence,c,g,e,ref=r3_fixture(tmp_path)
    (root/ref['path']).write_text(columns,encoding='utf8')
    with pytest.raises(ValueError,match=reason):load_series(root,ref)


def test_actual_johansson_digitized_curve_is_readable_but_unreviewed():
    from evaluator.task_loader import ROOT,load
    folder=ROOT/'references/experiments/round3-digitization/johansson_location4_FF02'
    csv_path=folder/'digitized_curve.csv'
    ref={'path':csv_path.relative_to(ROOT).as_posix(),'sensor_id':'FF02','data_tier':'R3',
         'digitization':load(folder/'digitization_quality.json')}
    ref['digitization']['provenance']=[{'path':(folder/name).relative_to(ROOT).as_posix(),
        'sha256':sha256(folder/name),'role':role} for name,role in (
        ('source_panel.png','source_image'),('calibration.json','calibration'),
        ('pixel_points.csv','picked_points'),('digitized_curve.csv','digitized_csv'))]
    series=load_series(ROOT,ref)
    assert len(series['time_s'])>100 and max(series['overpressure_pa'])>1000
    result=compare_reference(ref,{}, {'window_s':[0,.01],'metrics':['peak']},comparison_kind='gold_vs_experiment',root=ROOT)
    assert result['status']=='not_evaluable' and result['metrics']=={}
    assert 'digitization_human_review_required' in result['reasons']
    assert 'unverified_physical_match' in result['reasons']
    assert not any('digitized_payload:' in reason for reason in result['reasons'])
