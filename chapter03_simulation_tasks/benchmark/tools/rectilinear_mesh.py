"""One hex block with explicit per-cell multi-grading for a wall-free domain."""


def dictionary(axes):
    lo=[a[0] for a in axes];hi=[a[-1] for a in axes]
    x,y,z=lo;X,Y,Z=hi
    vertices=[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)]
    grading=[]
    for axis in axes:
        # OF9 normalises both length and cell weights. Each section has one cell
        # and expansion1, giving exactly the predefined Cartesian axis intervals.
        grading.append('('+' '.join('('+format(b-a,'.17g')+' 1 1)' for a,b in zip(axis,axis[1:]))+')')
    return ('FoamFile {version 2.0; format ascii; class dictionary; object blockMeshDict;}\n'
        'convertToMeters 1;\nvertices ('+' '.join('('+' '.join(map(str,v))+')' for v in vertices)+');\n'
        'blocks (hex (0 1 2 3 4 5 6 7) ('+' '.join(str(len(a)-1) for a in axes)+') '
        'simpleGrading ('+' '.join(grading)+'));\nedges ();\nboundary ('
        'walls {type wall; faces ();} outlet {type patch; faces '
        '((0 4 7 3)(1 2 6 5)(0 1 5 4)(3 7 6 2)(0 3 2 1)(4 5 6 7));});\nmergePatchPairs ();\n')
