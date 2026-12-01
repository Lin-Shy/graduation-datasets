import struct
import pytest
from evaluator.foam_mesh import read_mesh

LAYOUT={'byte_order':'little','label_bits':32,'scalar_bits':64}


def cube(folder,binary=False):
    points=[(0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1)]
    faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    def write(name,cls,payload):
        header=f'FoamFile {{ format {"binary" if binary else "ascii"}; class {cls}; object {name}; }}\n'.encode()
        (folder/name).write_bytes(header+payload)
    if binary:
        write('points','vectorField',b'8\n('+struct.pack('<24d',*(x for p in points for x in p))+b')')
        write('faces','faceCompactList',b'7\n('+struct.pack('<7i',*range(0,25,4))+b')\n24\n('+struct.pack('<24i',*(x for f in faces for x in f))+b')')
        write('owner','labelList',b'6\n('+struct.pack('<6i',*([0]*6))+b')')
        write('neighbour','labelList',b'0\n()')
    else:
        write('points','vectorField',('8\n('+' '.join('('+' '.join(map(str,p))+')' for p in points)+')').encode())
        write('faces','faceList',('6\n('+' '.join('4('+' '.join(map(str,p))+')' for p in faces)+')').encode())
        write('owner','labelList',b'6(0 0 0 0 0 0)');write('neighbour','labelList',b'0()')


@pytest.mark.parametrize('binary',[False,True])
def test_independent_oriented_cell_volume_and_centroid(tmp_path,binary):
    cube(tmp_path,binary);m=read_mesh(tmp_path,LAYOUT)
    assert m['cell_count']==1 and m['volume_m3']==pytest.approx(1.)
    assert m['cell_centres_m'][0]==pytest.approx([.5,.5,.5])


def test_inverted_cell_is_rejected(tmp_path):
    cube(tmp_path)
    p=tmp_path/'points';p.write_text(p.read_text().replace('(1 ','(-1 '))
    with pytest.raises(ValueError,match='nonpositive'):read_mesh(tmp_path,LAYOUT)


def test_truncated_binary_mesh_is_rejected(tmp_path):
    cube(tmp_path,True);p=tmp_path/'points';p.write_bytes(p.read_bytes()[:-10])
    with pytest.raises(ValueError,match='binary_length'):read_mesh(tmp_path,LAYOUT)
