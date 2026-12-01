"""Parser controls, including malformed binary and false pressure dimensions."""
import struct
import pytest
from evaluator.foam_fields import read_field
from evaluator.physical_validator import validate_physical

LAYOUT={'byte_order':'little','scalar_bits':64,'label_bits':32}


def field(tmp_path,values=(101298.,200000.),arch=True):
    p=tmp_path/'p'
    header='FoamFile {format binary; class volScalarField; '+('arch "LSB;label=32;scalar=64";' if arch else '')+'}\n'
    p.write_bytes(header.encode()+b'dimensions [1 -1 -2 0 0 0 0];\ninternalField nonuniform List<scalar> 2\n('
                  +struct.pack('<2d',*values)+b');\nboundaryField {}\n')
    return p


def test_binary_native_and_explicit_layout(tmp_path):
    assert read_field(field(tmp_path))['internal']==[101298.,200000.]
    p=field(tmp_path,arch=False)
    with pytest.raises(ValueError,match='layout_not_frozen'):read_field(p)
    assert read_field(p,LAYOUT)['count']==2


def test_binary_nonfinite_truncation_and_layout_mismatch(tmp_path):
    with pytest.raises(ValueError,match='nonfinite'):read_field(field(tmp_path,(float('nan'),1.)))
    p=field(tmp_path);p.write_bytes(p.read_bytes().replace(b'List<scalar> 2',b'List<scalar> 3'))
    with pytest.raises(ValueError,match='length_mismatch'):read_field(p)
    p=field(tmp_path)
    with pytest.raises(ValueError,match='layout_mismatch'):read_field(p,{**LAYOUT,'byte_order':'big'})


def test_ascii_vector_and_boundary_nonfinite(tmp_path):
    p=tmp_path/'U';p.write_text('FoamFile {format ascii;} internalField nonuniform List<vector> 2 ((1 2 3) (4 5 6)); boundaryField {}')
    assert read_field(p)['internal']==[1.,2.,3.,4.,5.,6.]
    p.write_text('FoamFile {format ascii;} internalField uniform (0 0 0); boundaryField {outlet {value uniform (nan 0 0);}}')
    with pytest.raises(ValueError,match='nonfinite'):read_field(p)


def test_pressure_dimensions_not_silently_assumed(tmp_path):
    (tmp_path/'1').mkdir();p=tmp_path/'1/p'
    p.write_text('FoamFile {format ascii;} dimensions [0 2 -2 0 0 0 0]; internalField uniform 101298;')
    errors=validate_physical(tmp_path,{'required_fields':['p'],'field_bounds':[],
        'field_dimensions':{'p':[1,-1,-2,0,0,0,0]}})
    assert any('dimensions_mismatch' in e for e in errors)


def test_comments_cannot_substitute_a_valid_internal_field(tmp_path):
    p=tmp_path/'p'
    p.write_text('FoamFile {format ascii;} /* internalField uniform 101298; */\n'
                 'dimensions [1 -1 -2 0 0 0 0];\ninternalField uniform nan;')
    with pytest.raises(ValueError,match='nonfinite'):read_field(p)
    p.write_text('FoamFile {format ascii;} // internalField uniform nan;\n'
                 'dimensions [1 -1 -2 0 0 0 0]; internalField uniform 101298; '
                 'boundaryField { outlet { /* value uniform nan; */ } }')
    assert read_field(p)['internal']==[101298.]


def test_native_zero_face_boundary_list_is_allowed_but_empty_internal_is_not(tmp_path):
    p=field(tmp_path)
    p.write_bytes(p.read_bytes().replace(b'boundaryField {}',b'boundaryField {unused {value nonuniform List<scalar> 0;}}'))
    assert read_field(p)['internal']==[101298.,200000.]
    p.write_text('FoamFile {format ascii;} internalField nonuniform List<scalar> 0;')
    with pytest.raises(ValueError,match='empty_internal'):read_field(p)
