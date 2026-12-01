"""Conformal rigid-box mesh with an exactly cell-aligned brick source.

Geometry writer is shared with the frozen spherical builder; its spherical
initialization is replaced here before anything is executed natively.
"""
import math
from cartesian_supplement_mesh import build as sphere_build, header, vec


def build(case, axes, counts, solids, centre, dimensions, mass, rho, phase):
    bounds = [[c-d/2 for c, d in zip(centre, dimensions)],
              [c+d/2 for c, d in zip(centre, dimensions)]]
    lo, hi = bounds
    assert all(ax[0] < a < b < ax[-1] for ax, a, b in zip(axes, lo, hi))
    assert not any(all(max(a, x) < min(b, y) for a, b, x, y in
                       zip(lo, hi, sl, sh)) for sl, sh in solids)
    for q in range(3):
        assert lo[q] in axes[q] and hi[q] in axes[q], 'Source faces must be mesh faces'
    # This call writes the unchanged conformal block geometry. Its temporary
    # sphere is only an implementation scaffold and is never dispatched.
    radius = min(dimensions)/3
    mesh = sphere_build(case, axes, counts, solids, centre, radius,
                        rho*4*math.pi*radius**3/3, rho, phase)
    expanded = [[ax[j]+(ax[j+1]-ax[j])*i/n
                 for j, n in enumerate(counts[q]) for i in range(n)] + [ax[-1]]
                for q, ax in enumerate(axes)]
    source_counts = [sum(a >= lo[q]-1e-13 and b <= hi[q]+1e-13
                         for a, b in zip(ax, ax[1:]))
                     for q, ax in enumerate(expanded)]
    actual = rho*math.prod(b-a for a, b in zip(lo, hi))
    assert math.isclose(actual, mass, rel_tol=1e-12)
    inset_lo = [a+(b-a)*1e-8 for a, b in zip(lo, hi)]
    inset_hi = [b-(b-a)*1e-8 for a, b in zip(lo, hi)]
    (case/'system/setFieldsDict').write_text(
        header('setFieldsDict')+
        f'defaultFieldValues (volScalarFieldValue alpha.{phase} 0);\n'
        'regions (boxToCell { box '+vec(inset_lo)+' '+vec(inset_hi)+
        f'; fieldValues (volScalarFieldValue alpha.{phase} 1); }});\n', encoding='utf8')
    mesh.update(source_cells=math.prod(source_counts), local_mass_kg=actual,
                source_volume_correction_relative=0., source_bounds_m=bounds,
                source_assignment='exact cell-aligned box; alpha=1; no sphere retained')
    return mesh
