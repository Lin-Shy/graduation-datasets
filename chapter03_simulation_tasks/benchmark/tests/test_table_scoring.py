from evaluator.scoring import evaluate
from evaluator.task_loader import dump
from helpers import ready_fixture,seal
from applicability_fixture import qualify


def test_published_table_summary_reports_only_available_metrics(tmp_path):
    root,t,case,evidence,c,g,e=ready_fixture(tmp_path)
    reference={k:v for k,v in g['series'][0].items() if k not in ('path','time_unit','pressure_unit')}
    qualify(root,reference)
    reference['observations']=[{'quantity':'peak_overpressure','value':2.,'unit':'Pa'},
        {'quantity':'arrival_time','value':.1,'unit':'s','definition':'unverified_published_definition'}]
    g['experiments']=[{'form':'published_scalar_table','sensor_id':'P1','reference':reference,'contract':c['comparisons'][0]}]
    dump(root/t['reference']['gold_manifest'],g)
    result=evaluate(t,case,evidence,root)
    assert result['strict_pass'] is True
    summary=result['experiment_summary']['agent_vs_experiment']
    assert summary['status']=='partial'
    assert summary['peak_ape_or_mape_percent']['value']==0.
    assert summary['arrival_MAE_s'] is None
    comparison=next(iter(result['experiment_metrics'].values()))['agent_vs_experiment']
    assert comparison['formal_metric_eligibility']['peak_overpressure_error']
    assert not comparison['formal_metric_eligibility']['arrival_time_error']


def test_failed_execution_does_not_receive_table_accuracy(tmp_path):
    root,t,case,evidence,c,g,e=ready_fixture(tmp_path)
    g['experiments']=[{'form':'published_scalar_table','sensor_id':'P1','reference':None,'contract':{}}]
    dump(root/t['reference']['gold_manifest'],g)
    (evidence/'solver.log').write_text('Time = 0.1\nEnd\n');seal(case,evidence,e)
    result=evaluate(t,case,evidence,root)
    assert not result['strict_pass']
    assert result['experiment_summary']['agent_vs_experiment']['status']=='not_evaluable'
    assert result['experiment_summary']['agent_vs_experiment']['peak_ape_or_mape_percent']['value'] is None
