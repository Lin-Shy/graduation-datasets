from tools.round3_numerical_review import first_crossing, pressure


def test_diagnostic_crossing_uses_first_upcrossing_and_linear_interpolation():
    assert first_crossing([0., .1, .2, .3], [0., 2000., 0., 3000.]) == .05


def test_diagnostic_crossing_does_not_treat_initial_positive_sample_as_arrival():
    assert first_crossing([0., .1], [2000., 3000.]) is None


def test_diagnostic_crossing_missing_threshold_is_explicit():
    assert first_crossing([0., .1], [0., 999.]) is None


def test_pressure_loader_preserves_sensor_identity_and_order(tmp_path):
    path = tmp_path / 'pressure.csv'
    path.write_text('time_s,sensor_id,overpressure_pa\n0,P2,20\n0,P1,10\n1,P2,25\n1,P1,15\n')
    assert pressure(path) == {'P1': ([0.,1.], [10.,15.]), 'P2': ([0.,1.], [20.,25.])}
