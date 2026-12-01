from __future__ import annotations
import re
import math
import sys
from bisect import bisect_right
from .task_loader import safe_path
from .execution_validator import final_time
from .foam_fields import read_field
from .foam_mesh import read_mesh
from .phase_closure import validate_phase_closure
from .temperature_applicability import validate_temperature_rules


def validate_initial_phase_mass(case,constraints,binary_layout=None):
    """Independent actual mesh/initial alpha/rho integration, not dictionary claims."""
    errors=[]
    if not constraints:return errors
    try:mesh=read_mesh(safe_path(case,'constant/polyMesh'),binary_layout or {})
    except (ValueError,OSError,KeyError) as e:return ['initial_phase_mesh:'+str(e)]
    count=mesh['cell_count']
    for rule in constraints:
        phase=rule['phase']
        try:
            alpha_field=read_field(safe_path(case,'0/alpha.'+phase),binary_layout)
            rho_field=read_field(safe_path(case,'0/rho.'+phase),binary_layout)
            if alpha_field['dimensions']!=[0]*7 or rho_field['dimensions']!=[1,-3,0,0,0,0,0]:
                raise ValueError('initial_phase_dimensions_mismatch')
            alpha=alpha_field['internal'];rho=rho_field['internal']
            if len(alpha)==1:alpha=alpha*count
            if len(rho)==1:rho=rho*count
            if len(alpha)!=count or len(rho)!=count:raise ValueError('initial_phase_cell_count')
            if any(a<0 or a>1 for a in alpha):raise ValueError('initial_phase_alpha_bounds')
            if any(r<=0 for a,r in zip(alpha,rho) if a>0):raise ValueError('initial_phase_density_bounds')
            expected=rule['mass_kg']
            if not math.isfinite(expected) or expected<=0:raise ValueError('invalid_target_phase_mass')
            density=rule['density_kg_m3']
            if not math.isfinite(density) or density<=0:raise ValueError('invalid_target_phase_density')
            if any(abs(r-density)>128*sys.float_info.epsilon*density for a,r in zip(alpha,rho) if a>0):
                errors.append('initial_phase_density_mismatch:'+phase)
            actual=math.fsum(a*r*v for a,r,v in zip(alpha,rho,mesh['cell_volumes_m3']))
            # Frozen IEEE754 accumulation/geometry budget, not a pressure-score epsilon.
            budget=rule['roundoff_operations_per_cell']*count*sys.float_info.epsilon*expected
            if not math.isfinite(budget) or budget<0:raise ValueError('invalid_mass_roundoff_budget')
            if not math.isfinite(actual) or abs(actual-expected)>budget:errors.append('initial_phase_mass_mismatch:'+phase)
            sphere=rule.get('source_sphere')
            if sphere:
                axes=sphere['axis_boundaries_m'];centre=sphere['centre_m'];radius=sphere['radius_m']
                if len(axes)!=3 or len(centre)!=3 or not math.isfinite(radius) or radius<=0:
                    raise ValueError('invalid_source_sphere')
                if any(len(axis)<2 or any(not math.isfinite(x) for x in axis) or
                       any(b<=a for a,b in zip(axis,axis[1:])) for axis in axes) or any(not math.isfinite(x) for x in centre):
                    raise ValueError('invalid_source_axes')
                outside=False;hole=False
                for fraction,point in zip(alpha,mesh['cell_centres_m']):
                    indices=[bisect_right(axis,point[q])-1 for q,axis in enumerate(axes)]
                    if any(i<0 or i>=len(axes[q])-1 for q,i in enumerate(indices)):
                        raise ValueError('source_cell_outside_frozen_axes')
                    lo=[axes[q][i] for q,i in enumerate(indices)];hi=[axes[q][i+1] for q,i in enumerate(indices)]
                    closest=sum(max(lo[q]-centre[q],0.,centre[q]-hi[q])**2 for q in range(3))
                    farthest=sum(max(abs(lo[q]-centre[q]),abs(hi[q]-centre[q]))**2 for q in range(3))
                    outside|=fraction>0 and closest>=radius**2
                    hole|=fraction<1 and farthest<=radius**2
                if outside:errors.append('initial_phase_outside_source_sphere:'+phase)
                if hole:errors.append('initial_phase_interior_source_hole:'+phase)
        except (ValueError,OSError,KeyError,OverflowError,TypeError) as e:errors.append('initial_phase:'+phase+':'+str(e))
    return errors


def scalar_field(path,binary_layout=None):
    return read_field(path,binary_layout)['internal']


def validate_physical(case,contract):
    errors=validate_initial_phase_mass(case,contract.get('initial_phase_mass_constraints',[]),contract.get('binary_layout'))
    errors+=validate_temperature_rules(case,contract)
    try:_,directory=final_time(case)
    except ValueError as e:return [str(e)]
    if contract.get('phase_closure') is not None:
        try:
            meshes=[(-1.,safe_path(case,'constant/polyMesh'))]
            for candidate in case.iterdir():
                try:time=float(candidate.name)
                except ValueError:continue
                if time<=float(directory.name) and (candidate/'polyMesh').is_dir():
                    meshes.append((time,candidate/'polyMesh'))
            mesh_directory=max(meshes,key=lambda item:item[0])[1]
            mesh=read_mesh(mesh_directory,contract.get('binary_layout'))
            errors += validate_phase_closure(directory, contract['phase_closure'], contract.get('binary_layout'),
                                             actual_cell_count=mesh['cell_count'])
        except (ValueError,OSError,KeyError,TypeError) as e:
            errors.append('phase_closure_actual_mesh:'+str(e))
    for field in contract['required_fields']:
        try:
            parsed=read_field(safe_path(directory,field),contract.get('binary_layout'))
            expected=contract.get('field_dimensions',{}).get(field)
            if expected is not None and parsed['dimensions']!=expected:raise ValueError('field_dimensions_mismatch')
        except (ValueError,OSError,UnicodeError) as e:errors.append(f'invalid_required_field:{field}:{e}')
    for bound in contract['field_bounds']:
        # A verified opt-in temperature rule supplies its representation and
        # applicability. Invalid rules already add a failing policy error.
        if any(r.get('field')==bound['field'] for r in contract.get('temperature_checks',[])):
            continue
        try:
            values=scalar_field(safe_path(directory,bound['field']),contract.get('binary_layout'))
            if 'minimum_exclusive' in bound and min(values)<=bound['minimum_exclusive']:errors.append('unphysical_minimum:'+bound['field'])
            if 'minimum' in bound and min(values)<bound['minimum']:errors.append('unphysical_minimum:'+bound['field'])
            if 'maximum' in bound and max(values)>bound['maximum']:errors.append('unphysical_maximum:'+bound['field'])
        except (ValueError,OSError,UnicodeError) as e:errors.append(f"invalid_field:{bound['field']}:{e}")
    for activation in contract.get('required_phase_activation',[]):
        phase=activation['phase']
        try:
            alpha=scalar_field(safe_path(directory,'alpha.'+phase),contract.get('binary_layout'))
            progress=scalar_field(safe_path(directory,'lambda.'+phase),contract.get('binary_layout'))
            if len(alpha)==1:alpha=alpha*len(progress)
            if len(progress)==1:progress=progress*len(alpha)
            if len(alpha)!=len(progress):raise ValueError('phase_activation_field_count_mismatch')
            if not any(a>activation['minimum_alpha'] and p>0 for a,p in zip(alpha,progress)):
                errors.append('required_phase_not_activated:'+phase)
        except (ValueError,OSError,UnicodeError) as e:errors.append('phase_activation:'+phase+':'+str(e))
    return errors
