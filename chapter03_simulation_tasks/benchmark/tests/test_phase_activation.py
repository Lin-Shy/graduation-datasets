from evaluator.physical_validator import validate_physical


def test_required_second_charge_cannot_remain_unreacted(tmp_path):
    folder=tmp_path/'1';folder.mkdir()
    (folder/'alpha.tnt').write_text('internalField uniform 1;')
    (folder/'lambda.tnt').write_text('internalField uniform 0;')
    c={'required_fields':['alpha.tnt','lambda.tnt'],'field_bounds':[],
        'required_phase_activation':[{'phase':'tnt','minimum_alpha':1e-6}]}
    assert 'required_phase_not_activated:tnt' in validate_physical(tmp_path,c)
    (folder/'lambda.tnt').write_text('internalField uniform .5;')
    assert not validate_physical(tmp_path,c)


def test_phase_fraction_has_no_implicit_negative_epsilon(tmp_path):
    folder=tmp_path/'1';folder.mkdir();(folder/'alpha.tnt').write_text('internalField uniform -1e-23;')
    c={'required_fields':['alpha.tnt'],'field_bounds':[{'field':'alpha.tnt','minimum':0.}]}
    assert 'unphysical_minimum:alpha.tnt' in validate_physical(tmp_path,c)
