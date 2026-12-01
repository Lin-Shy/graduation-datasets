import pytest
from tools.restart_probes import read_restart_probe


def test_restart_uses_saved_checkpoint_and_preserves_absolute_time(tmp_path):
    (tmp_path/'old').write_text('# Probe 0 (0 0 0)\n0 100\n1 110\n2 999\n')
    (tmp_path/'new').write_text('# Probe 0 (0 0 0)\n1 110\n1.5 120\n2 130\n')
    probe={'path':'ignored','column_index':0,'position_m':[0.,0.,0.],
        'input_pressure_unit':'Pa','input_pressure_definition':'absolute_static','baseline_pa':100.,
        'sensor_id':'P1','sampling_kind':'point_static','normal':None}
    contract={'condition_id':'fixed','coordinate_system':'SI','pressure_definition':'gauge_static'}
    restart={'checkpoint_time_s':1.,'previous_probe_path':'old','resumed_probe_path':'new'}
    r=read_restart_probe(tmp_path,probe,contract,restart)
    assert r['time_s']==[0.,1.,1.5,2.] and r['overpressure_pa']==[0.,10.,20.,30.]
    (tmp_path/'new').write_text('# Probe 0 (0 0 0)\n0.5 110\n2 130\n')
    with pytest.raises(ValueError,match='before_checkpoint'):read_restart_probe(tmp_path,probe,contract,restart)
    (tmp_path/'new').write_text('# Probe 0 (1 0 0)\n1 110\n2 130\n')
    with pytest.raises(ValueError,match='position_mismatch'):read_restart_probe(tmp_path,probe,contract,restart)
