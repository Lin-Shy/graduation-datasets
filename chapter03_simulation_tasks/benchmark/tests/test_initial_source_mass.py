import pytest
from test_mesh_geometry import cube,LAYOUT
from evaluator.physical_validator import validate_initial_phase_mass


@pytest.mark.parametrize('binary_mesh',[False,True])
def test_actual_initial_mass_rejects_wrong_charge_even_with_correct_eos(tmp_path,binary_mesh):
    mesh=tmp_path/'constant/polyMesh';mesh.mkdir(parents=True);cube(mesh,binary_mesh)
    initial=tmp_path/'0';initial.mkdir()
    def field(name,value):
        dimensions='[1 -3 0 0 0 0 0]' if name.startswith('rho.') else '[0 0 0 0 0 0 0]'
        (initial/name).write_text('FoamFile {format ascii; class volScalarField; object '+name+';}\n'
            'dimensions '+dimensions+'; internalField uniform '+str(value)+'; boundaryField {}')
    rule=[{'phase':'c4','density_kg_m3':1601,'mass_kg':400.25,'roundoff_operations_per_cell':128}]
    field('alpha.c4',.25);field('rho.c4',1601)
    assert validate_initial_phase_mass(tmp_path,rule,LAYOUT)==[]
    field('alpha.c4',0)
    assert 'initial_phase_mass_mismatch:c4' in validate_initial_phase_mass(tmp_path,rule,LAYOUT)
    field('alpha.c4',.25);field('rho.c4',1600)
    assert 'initial_phase_mass_mismatch:c4' in validate_initial_phase_mass(tmp_path,rule,LAYOUT)
    field('alpha.c4',.5);field('rho.c4',800.5)
    assert 'initial_phase_density_mismatch:c4' in validate_initial_phase_mass(tmp_path,rule,LAYOUT)
    field('alpha.c4',-.00000000001)
    assert any('alpha_bounds' in e for e in validate_initial_phase_mass(tmp_path,rule,LAYOUT))
    field('alpha.c4',.25);field('rho.c4',1601)
    path=initial/'rho.c4';path.write_text(path.read_text().replace('[1 -3 0 0 0 0 0]','[0 0 0 0 0 0 0]'))
    assert any('dimensions_mismatch' in e for e in validate_initial_phase_mass(tmp_path,rule,LAYOUT))


@pytest.mark.parametrize('binary_mesh',[False,True])
def test_actual_source_support_rejects_wrong_position_with_identical_mass(tmp_path,binary_mesh):
    mesh=tmp_path/'constant/polyMesh';mesh.mkdir(parents=True);cube(mesh,binary_mesh)
    initial=tmp_path/'0';initial.mkdir()
    for name,dimensions,value in [('alpha.c4','[0 0 0 0 0 0 0]',.25),('rho.c4','[1 -3 0 0 0 0 0]',1601)]:
        (initial/name).write_text('FoamFile {format ascii; class volScalarField; object '+name+';}\n'
            'dimensions '+dimensions+'; internalField uniform '+str(value)+'; boundaryField {}')
    sphere={'centre_m':[.5,.5,.5],'radius_m':.1,'axis_boundaries_m':[[0,1]]*3}
    rule=[{'phase':'c4','density_kg_m3':1601,'mass_kg':400.25,'roundoff_operations_per_cell':128,'source_sphere':sphere}]
    assert validate_initial_phase_mass(tmp_path,rule,LAYOUT)==[]
    sphere['centre_m']=[2,2,2]
    assert validate_initial_phase_mass(tmp_path,rule,LAYOUT)==['initial_phase_outside_source_sphere:c4']
    sphere['centre_m']=[.5,.5,.5];sphere['radius_m']=2
    assert validate_initial_phase_mass(tmp_path,rule,LAYOUT)==['initial_phase_interior_source_hole:c4']
