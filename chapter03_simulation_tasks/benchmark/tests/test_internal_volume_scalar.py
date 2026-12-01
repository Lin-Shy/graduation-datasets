import struct
import pytest
from evaluator.foam_fields import read_internal_volume_scalar,read_field


def test_native_binary_internal_scalar_preserves_payload_and_file(tmp_path):
    p=tmp_path/'tIgn.c4';raw=(b'FoamFile {format binary; class volScalarField::Internal;}\n'
        b'dimensions [0 0 1 0 0 0 0];\nvalue nonuniform List<scalar> 2 ('+
        struct.pack('<dd',1e-5,2e-5)+b');\n')
    p.write_bytes(raw)
    layout={'byte_order':'little','scalar_bits':64,'label_bits':32}
    result=read_internal_volume_scalar(p,layout)
    assert result['internal']==[1e-5,2e-5] and result['dimensions']==[0,0,1,0,0,0,0]
    assert p.read_bytes()==raw
    with pytest.raises(ValueError,match='missing_internal_field'):read_field(p,layout)


def test_comment_cannot_impersonate_internal_field_class(tmp_path):
    p=tmp_path/'bad';p.write_bytes(b'FoamFile {class volScalarField;} /*class volScalarField::Internal;*/\nvalue uniform 1;')
    with pytest.raises(ValueError,match='not_declared_internal_volume_scalar'):read_internal_volume_scalar(p)


def test_truncated_internal_binary_is_rejected(tmp_path):
    p=tmp_path/'bad';p.write_bytes(b'FoamFile {format binary; class volScalarField::Internal;}\nvalue nonuniform List<scalar> 2 ('+struct.pack('<d',1.)+b');')
    with pytest.raises(ValueError,match='binary_field_length_mismatch'):
        read_internal_volume_scalar(p,{'byte_order':'little','scalar_bits':64,'label_bits':32})
