import pytest
from evaluator.output_validator import read_probe


def test_probe_header_rounding_has_only_declared_tolerance(tmp_path):
    (tmp_path/'p').write_text('# Probe 0 (0.6 0.0999048221582 0)\n0 101300\n.004 101400\n')
    probe={'path':'p','column_index':0,'position_m':[.6,.09990482215818578,0.],
        'sensor_id':'P1','sampling_kind':'wall_static_pressure','normal':None,
        'input_pressure_unit':'Pa','input_pressure_definition':'absolute_static','baseline_pa':101300.}
    contract={'condition_id':'synthetic','coordinate_system':'SI','pressure_definition':'gauge_static'}
    with pytest.raises(ValueError,match='position_mismatch'):read_probe(tmp_path,probe,contract)
    probe['coordinate_tolerance_m']=1e-11
    result=read_probe(tmp_path,probe,contract)
    assert result['overpressure_pa']==[0,100]
    probe['position_m'][1]+=.001
    with pytest.raises(ValueError,match='position_mismatch'):read_probe(tmp_path,probe,contract)


def test_nonfinite_probe_position_is_never_accepted(tmp_path):
    (tmp_path/'p').write_text('# Probe 0 (nan 0 0)\n0 1\n1 2\n')
    with pytest.raises(ValueError,match='position_mismatch'):
        read_probe(tmp_path,{'path':'p','column_index':0,'position_m':[0.,0.,0.]},{})
