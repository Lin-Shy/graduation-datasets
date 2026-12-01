"""Fixed sphere/Cartesian-cell volume quadrature for author numerical cases.

This is an explicit new initialisation method, never an experimental parameter.
Boundary fractions use recursive subdivision depth4 (16 samples per dimension),
then a bounded global correction conserves the analytic spherical volume.
Geometry must contain the complete sphere and no intersecting solid.
"""
import math


def sphere_fraction(lo,hi,centre,radius,depth=4):
    closest=sum(max(lo[q]-centre[q],0.,centre[q]-hi[q])**2 for q in range(3))
    if closest>=radius**2:return 0.
    farthest=sum(max(abs(lo[q]-centre[q]),abs(hi[q]-centre[q]))**2 for q in range(3))
    if farthest<=radius**2:return 1.
    mid=[(a+b)/2 for a,b in zip(lo,hi)]
    if depth==0:return float(sum((mid[q]-centre[q])**2 for q in range(3))<radius**2)
    total=0.
    for i in range(8):
        a=[mid[q] if i&(1<<q) else lo[q] for q in range(3)]
        b=[hi[q] if i&(1<<q) else mid[q] for q in range(3)]
        total+=sphere_fraction(a,b,centre,radius,depth-1)/8
    return total


def regions(geometry,source):
    axes=geometry['axis_boundaries_m'];centre=source['centre_m'];radius=source['sphere_radius_m']
    for q in range(3):
        if not axes[q][0]<centre[q]-radius<centre[q]+radius<axes[q][-1]:raise ValueError('source_not_interior')
    rows=[]
    for cell in geometry['mesh_report']['fluid_blocks']:
        lo=[axes[q][cell[q]] for q in range(3)];hi=[axes[q][cell[q]+1] for q in range(3)]
        alpha=sphere_fraction(lo,hi,centre,radius)
        if alpha:
            volume=math.prod(b-a for a,b in zip(lo,hi));rows.append([lo,hi,alpha,volume])
    target=4*math.pi*radius**3/3
    quadrature=sum(a*v for _,_,a,v in rows)
    partial=[row for row in rows if row[2]<1]
    correction=target-quadrature
    capacity=sum(((1-row[2]) if correction>0 else row[2])*row[3] for row in partial)
    if not partial or capacity<abs(correction):raise ValueError('cannot_conserve_source_volume')
    for row in partial:
        room=(1-row[2]) if correction>0 else row[2]
        row[2]+=correction*room/capacity
        if not 0<=row[2]<=1:raise ValueError('fraction_out_of_bounds')
    actual=sum(a*v for _,_,a,v in rows)
    if not math.isclose(actual,target,rel_tol=1e-12):raise ValueError('source_volume_not_conserved')
    result=[]
    for lo,hi,alpha,_ in rows:
        # Shrink each box very slightly to select precisely its one cell centre.
        a=[x+(y-x)*1e-6 for x,y in zip(lo,hi)];b=[y-(y-x)*1e-6 for x,y in zip(lo,hi)]
        result.append('boxToCell { box ('+' '.join(map(str,a))+') ('+' '.join(map(str,b))+'); '
            'fieldValues (volScalarFieldValue alpha.c4 '+format(alpha,'.17g')+'); }')
    return '\n'.join(result),{'method':'recursive_depth4_bounded_conservative_sphere_fraction',
        'source_cells':len(rows),'mixed_cells':len(partial),'uncorrected_quadrature_volume_m3':quadrature,
        'analytic_volume_m3':target,'conserved_volume_m3':actual,'correction_relative_to_volume':correction/target,
        'design_note':'Author numerical initialisation, not calibrated against pressure results; spatial wave sensitivity remains required.'}
