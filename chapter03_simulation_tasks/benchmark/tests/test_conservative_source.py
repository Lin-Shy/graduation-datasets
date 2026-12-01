import math
from tools.conservative_source import sphere_fraction,regions


def test_sphere_fraction_inside_outside_and_symmetry():
    assert sphere_fraction([-.1]*3,[.1]*3,[0]*3,1)==1
    assert sphere_fraction([2]*3,[3]*3,[0]*3,1)==0
    assert sphere_fraction([0]*3,[1]*3,[0]*3,1)==sphere_fraction([-1]*3,[0]*3,[0]*3,1)


def test_fractional_initialisation_preserves_nominal_source_mass():
    axes=[[-1,-.5,0,.5,1] for _ in range(3)]
    blocks=[[i,j,k] for i in range(4) for j in range(4) for k in range(4)]
    text,record=regions({'axis_boundaries_m':axes,'mesh_report':{'fluid_blocks':blocks}},
                        {'centre_m':[0,0,0],'sphere_radius_m':.6})
    assert math.isclose(record['conserved_volume_m3'],4*math.pi*.6**3/3,rel_tol=1e-12)
    assert record['mixed_cells'] and 'boxToCell' in text
