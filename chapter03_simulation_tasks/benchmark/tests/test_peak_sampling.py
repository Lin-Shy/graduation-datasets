from evaluator.experimental_metrics import compare_history


def test_native_peak_is_not_lost_when_resampling():
    base={'condition_id':'synthetic','coordinate_system':'m','pressure_definition':'gauge_static',
          'sensor_id':'P','position_m':[0,0,0],'sampling_kind':'point_static','normal':None,
          'time_unit':'s','pressure_unit':'Pa'}
    ref={**base,'time_s':[0.,.5,1.],'overpressure_pa':[0.,1.,0.]}
    pred={**base,'time_s':[0.,.25,.5,1.],'overpressure_pa':[0.,10.,1.,0.]}
    result=compare_history(ref,pred,{'window_s':[0.,1.],'metrics':['peak'],'pressure_resolution_pa':0.})
    assert result['peak_ape_percent']['value']==900.
