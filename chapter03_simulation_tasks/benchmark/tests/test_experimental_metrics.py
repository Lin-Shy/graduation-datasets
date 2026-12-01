import pytest
from evaluator.experimental_metrics import ape_percent,summarize_ape,compare_history
from helpers import ready_fixture


def test_nearzero_mape_not_applicable_and_single_sensor_is_ape():
    assert ape_percent(0,1,resolution=0)['status']=='not_applicable'
    assert ape_percent(.1,1,resolution=.2)['value'] is None
    row=ape_percent(100,110,resolution=0)
    assert row['value']==10 and summarize_ape([row])['name']=='APE'
    assert summarize_ape([row,row])['name']=='MAPE'


def test_aligned_history_known_errors(tmp_path):
    root,t,case,evidence,c,g,e=ready_fixture(tmp_path)
    from evaluator.output_validator import read_csv_series
    s=read_csv_series(root,g['series'][0]);p=dict(s);p['overpressure_pa']=[0,4,0]
    result=compare_history(s,p,c['comparisons'][0])
    assert result['peak_ape_percent']['value']==100
    assert result['impulse_ape_percent']['value']==100
    assert result['arrival_error_s']==.125


@pytest.mark.parametrize('field,value',[('pressure_definition','absolute_static'),('time_unit','ms'),('pressure_unit','bar'),('position_m',[1,0,0]),('normal',[1,0,0]),('condition_id','another-shot')])
def test_incomparable_physical_definitions_rejected(tmp_path,field,value):
    root,t,case,evidence,c,g,e=ready_fixture(tmp_path)
    from evaluator.output_validator import read_csv_series
    s=read_csv_series(root,g['series'][0]);p=dict(s);p[field]=value
    with pytest.raises(ValueError):compare_history(s,p,c['comparisons'][0])
