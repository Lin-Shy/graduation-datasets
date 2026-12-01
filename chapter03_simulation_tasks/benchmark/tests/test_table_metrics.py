import pytest
from evaluator.table_metrics import compare_observations


def series():
    return {'condition_id':'synthetic','sensor_id':'P1','position_m':[0,0,0],'sampling_kind':'point_static',
        'normal':None,'coordinate_system':'SI','pressure_definition':'gauge_static','time_unit':'s','pressure_unit':'Pa',
        'time_s':[0,.5,1],'overpressure_pa':[0,4,0]}


def test_missing_table_is_not_zero_error():
    r=compare_observations(None,series(),{})
    assert r['status']=='not_evaluable' and not r['metrics']


def test_table_only_supports_measured_quantities():
    s=series();ref={**s,'observations':[{'quantity':'peak_overpressure','value':2.,'unit':'Pa'},
        {'quantity':'arrival_time','value':.2,'unit':'s','definition':'first_peak_arrival'}]}
    r=compare_observations(ref,s,{'window_s':[0,1],'pressure_resolution_pa':0.,'arrival_threshold_pa':1.})
    assert r['metrics']['peak_overpressure_error']['value']==100.
    assert r['metrics']['arrival_time_error']['status']=='not_evaluable'
    assert r['history_nrmse']['status']=='not_evaluable'


def test_table_units_must_be_explicitly_converted():
    s=series();ref={**s,'observations':[{'quantity':'peak_overpressure','value':.002,'unit':'kPa'}]}
    with pytest.raises(ValueError,match='units'):compare_observations(ref,s,{'window_s':[0,1]})


def test_near_zero_table_reference_is_not_a_pass():
    s=series();ref={**s,'observations':[{'quantity':'peak_overpressure','value':0.,'unit':'Pa'}]}
    r=compare_observations(ref,s,{'window_s':[0,1],'pressure_resolution_pa':1.})
    assert r['status']=='not_evaluable'
    assert r['metrics']['peak_overpressure_error']['value'] is None
