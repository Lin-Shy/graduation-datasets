"""Actual wedge mesh volume and charge diagnostics for A03/B07; no score fitting."""
from pathlib import Path
import argparse
import math
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.foam_mesh import read_mesh
from evaluator.execution_validator import final_time
from tools.check_reference_physics import scalar_values
from tools.audit_reference_runs import LAYOUT


def inspect(case, *, output_path=None):
    case=case.resolve();build=load(case.parent/(case.name+'-build.json'))
    if not (case.name=='A03' or case.name.startswith('B07')):raise ValueError('unsupported_wedge')
    mesh=read_mesh(case/'constant/polyMesh',LAYOUT);n=mesh['cell_count']
    if case.name=='A03':
        g=build['geometry'];angle=g['wedge_degrees'];radius=build['source']['radius_m']
        analytic_full=math.pi*((g['domain_axial_m'][1]-g['domain_axial_m'][0])*g['domain_radial_m'][1]**2-
            2*g['tube_half_length_m']*(g['outer_radius_m']**2-g['inner_radius_m']**2))
    else:
        angle=10.;radius=build['source']['radius_m'];tunnel_radius=.2 if case.name=='B07-2' else .182
        analytic_full=math.pi*(1.8*.254**2+4*tunnel_radius**2)
    alpha=scalar_values(case/'0/alpha.c4',n)
    initial_density=scalar_values(case/'0/rho.c4',n)
    wedge_mass=math.fsum(a*r*v for a,r,v in zip(alpha,initial_density,mesh['cell_volumes_m3']))
    phi=math.radians(angle)
    actual_source=sum(a*v for a,v in zip(alpha,mesh['cell_volumes_m3']))*360/angle
    nominal_source=4*math.pi*radius**3/3
    actual_full=mesh['volume_m3']*360/angle
    expected_faceted_full=analytic_full*math.sin(phi)/phi
    _,final=final_time(case);phase={};errors=[]
    for field in ('alpha.c4','lambda.c4'):
        data=scalar_values(final/field,n)
        phase[field]={'minimum':min(data),'maximum':max(data),'sha256':sha256(final/field)}
        if min(data)<0 or max(data)>1:errors.append('strict_phase_bounds:'+field)
    result={'kind':'independent_actual_static_wedge_diagnostics','case':case.relative_to(ROOT).as_posix(),
        'build_sha256':sha256(case.parent/(case.name+'-build.json')),'cell_count':n,'wedge_degrees':angle,
        'geometry':{'actual_wedge_volume_m3':mesh['volume_m3'],'equivalent_full_domain_volume_m3':actual_full,
            'analytic_full_domain_volume_m3':analytic_full,'relative_domain_volume_difference':(actual_full-analytic_full)/analytic_full,
            'expected_single_angular_cell_faceted_full_volume_m3':expected_faceted_full,
            'relative_difference_from_faceted_geometry':(actual_full-expected_faceted_full)/expected_faceted_full,
            'basis':'Frozen A03 tube/exterior dimensions or historical B07 chamber1.8m/r.254m and tunnel4m/r.182m(.2m inB07-2); faceted wedge approximation diagnosed, no acceptance threshold fitted.'},
        'source_resolution':{'analytic_sphere_volume_m3':nominal_source,'actual_equivalent_full_source_volume_m3':actual_source,
            'nominal_mass_kg':nominal_source*1601,'actual_initial_C4_mass_kg':wedge_mass*360/angle,
            'actual_wedge_phase_mass_kg':wedge_mass,'axisymmetric_revolution_mass_kg':wedge_mass*2*math.pi/math.sin(phi),
            'mass_definition':'actual_initial_C4_mass is the finite-volume wedge mass scaled by360/angle. Exact axial revolution instead scales by2pi/sin(angle) for this single angular cell; both reported to separate faceting and source discretisation.',
            'relative_volume_difference':(actual_source-nominal_source)/nominal_source},
        'phase_fields':phase,'errors':errors,'scientific_review':'pending',
        'mass_conservation':{'status':'not_evaluable','reason':'open_boundary_flux_not_integrated'},
        'limitations':['Volume agreement is insufficient to certify detailed geometry, curved-wall sampling or pressure convergence.',
            'No phase bounds relaxed; roundoff policy requires separate scientific review.']}
    dump(output_path or case.parent/(case.name+'-wedge-physics.json'),result);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--case',type=Path,required=True);a=p.parse_args()
    r=inspect(a.case);print(r['source_resolution'],r['geometry'],r['errors'])
