from pathlib import Path
import pytest
from evaluator.phase_closure import phase_closure, validate_phase_closure


def write_phase(folder, name, values, dimensions='0 0 0 0 0 0 0'):
    (folder/('alpha.'+name)).write_text(
        'FoamFile { version 2.0; format ascii; class volScalarField; object alpha.'+name+'; }\n'
        'dimensions ['+dimensions+'];\ninternalField nonuniform List<scalar>\n'+str(len(values))+
        '\n(\n'+'\n'.join(str(v) for v in values)+'\n);\nboundaryField {}\n', encoding='utf8')


def test_bounded_phases_can_have_large_closure_error(tmp_path):
    for name,values in [('a',[.2,.1]),('b',[.3,.2]),('gas',[.5,.6])]:
        write_phase(tmp_path,name,values)
    report=phase_closure(tmp_path,['a','b','gas'],2)
    assert report['individual_bounds_passed']
    assert report['maximum_absolute_residual']==pytest.approx(.1)
    assert report['worst_cell_index']==1
    assert validate_phase_closure(tmp_path,{'phases':['a','b','gas'],'cell_count':2,
        'maximum_absolute_residual':1e-12,'rationale':'test only'},None)==['phase_closure_residual_exceeded']


def test_no_default_policy_or_clipping(tmp_path):
    write_phase(tmp_path,'a',[-1e-23,.3]);write_phase(tmp_path,'b',[1.,.7])
    report=phase_closure(tmp_path,['a','b'],2)
    assert not report['individual_bounds_passed']
    assert report['acceptance_threshold'] is None
    assert validate_phase_closure(tmp_path,{'phases':['a','b'],'cell_count':2})==['phase_closure_policy_not_justified']


def test_rejects_different_mesh_or_dimensions(tmp_path):
    write_phase(tmp_path,'a',[.2,.3]);write_phase(tmp_path,'b',[.8,.7,.6])
    with pytest.raises(ValueError,match='mesh_count'):
        phase_closure(tmp_path,['a','b'],2)
    write_phase(tmp_path,'b',[.8,.7], '1 -3 0 0 0 0 0')
    with pytest.raises(ValueError,match='dimensions'):
        phase_closure(tmp_path,['a','b'],2)
