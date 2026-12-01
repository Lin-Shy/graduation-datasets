"""Independent actual-mesh/source-volume and closed-domain mass diagnostics."""
from pathlib import Path
import argparse
import math
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.foam_fields import read_field
from evaluator.foam_mesh import read_mesh
from evaluator.execution_validator import final_time
from tools.audit_reference_runs import LAYOUT


def scalar_values(path,n):
    result=read_field(path,LAYOUT)['internal']
    if len(result)==1:return result*n
    if len(result)!=n:raise ValueError('field_mesh_cell_count:'+str(path))
    return result


def inspect(case, *, output_path=None):
    case=case.resolve()
    build=load(case.parent/(case.name+'-build.json'))
    result={'case':str(case.relative_to(ROOT)),'input_record_sha256':sha256(case.parent/(case.name+'-build.json')),
            'checks':{},'errors':[],'scientific_review':'pending','thresholds_fitted':False}
    geometry=build.get('geometry',{})
    if 'domain_min_m' not in geometry:
        result['status']='not_evaluable';result['reason']='requires_wedge_or_dynamic_mesh_specialist_adapter'
        dump(output_path or case.parent/(case.name+'-physics.json'),result);return result
    try:
        mesh=read_mesh(case/'constant/polyMesh',LAYOUT);n=mesh['cell_count'];volumes=mesh['cell_volumes_m3']
        result['actual_mesh']={k:v for k,v in mesh.items() if k not in ('cell_volumes_m3','cell_centres_m')}
        axes=geometry.get('axis_boundaries_m')
        if axes is None:
            # Earlier immutable build records store the regular-grid definition.
            # Reconstruct from that definition; never infer intended geometry
            # from the computed mesh which is the object under inspection.
            dx=geometry['mesh_spacing_m']
            axes=[[round(a+i*dx,9) for i in range(round((b-a)/dx)+1)]
                  for a,b in zip(geometry['domain_min_m'],geometry['domain_max_m'])]
            for lo,hi in geometry['obstacles_m']:
                for q in range(3):axes[q]=sorted(set(axes[q]+[round(lo[q],9),round(hi[q],9)]))
        blocks=geometry['mesh_report']['fluid_blocks']
        expected={tuple(round((axes[q][cell[q]]+axes[q][cell[q]+1])/2,9) for q in range(3)) for cell in blocks}
        actual={tuple(round(x,9) for x in centre) for centre in mesh['cell_centres_m']}
        result['checks']['actual_geometry_matches_input']=len(expected)==n and actual==expected
        result['checks']['domain_bounds_match']=all(abs(a-b)<=1e-9 for a,b in zip(sum(mesh['bounds_m'],[]),geometry['domain_min_m']+geometry['domain_max_m']))
        if not all(result['checks'].values()):result['errors'].append('geometry_mismatch')
        alpha=scalar_values(case/'0/alpha.c4',n)
        if any(a<0 or a>1 for a in alpha):raise ValueError('initial_volume_fraction_bounds')
        source_volume=sum(v*a for v,a in zip(volumes,alpha));r=build['source']['sphere_radius_m']
        nominal=4*math.pi*r**3/3
        actual_rho_c4=scalar_values(case/'0/rho.c4',n)
        actual_initial_mass=math.fsum(a*d*v for a,d,v in zip(alpha,actual_rho_c4,volumes))
        result['source_resolution']={'nominal_spherical_volume_m3':nominal,'actual_initial_C4_volume_m3':source_volume,
            'nominal_mass_kg':nominal*1601,'actual_initial_C4_mass_kg':actual_initial_mass,
            'relative_volume_difference':(source_volume-nominal)/nominal,
            'interpretation':'diagnostic; nominal geometry and voxelised charge differ; resolution review required'}
        result['checks']['source_nonempty']=source_volume>0
        if not source_volume:result['errors'].append('empty_source')
        _,final=final_time(case)
        result['phase_fields']={}
        for field in ('alpha.c4','lambda.c4'):
            data=read_field(final/field,LAYOUT)
            result['phase_fields'][field]={'minimum':min(data['internal']),'maximum':max(data['internal']),
                'dimensions':data['dimensions'],'sha256':sha256(final/field)}
            if data['dimensions']!=[0]*7:result['errors'].append('phase_dimensions:'+field)
            if min(data['internal'])<0 or max(data['internal'])>1:result['errors'].append('strict_phase_bounds:'+field)
        if geometry['closed']:
            rc=scalar_values(case/'0/rho.c4',n);ra=scalar_values(case/'0/rho.air',n)
            initial=sum(v*(a*c+(1-a)*air) for v,a,c,air in zip(volumes,alpha,rc,ra))
            history=[]
            for folder in case.iterdir():
                try:t=float(folder.name)
                except ValueError:continue
                if t>0 and (folder/'rho').is_file():
                    rho=scalar_values(folder/'rho',n);mass=sum(v*d for v,d in zip(volumes,rho))
                    history.append({'time_s':t,'mass_kg':mass,'relative_drift':(mass-initial)/initial})
            result['closed_domain_mass']={'initial_mass_kg':initial,'history':sorted(history,key=lambda x:x['time_s']),
                'maximum_absolute_relative_drift':max((abs(x['relative_drift']) for x in history),default=None),
                'acceptance':'reported without post-hoc tolerance; requires independent scientific assessment'}
        else:result['mass_conservation']={'status':'not_evaluable','reason':'open_boundary_flux_not_integrated'}
        result['status']='diagnostics_complete' if not result['errors'] else 'failed'
    except (ValueError,OSError,KeyError) as e:
        result['status']='failed';result['errors'].append(str(e))
    dump(output_path or case.parent/(case.name+'-physics.json'),result);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True,type=Path);a=p.parse_args()
    for receipt in sorted(a.root.glob('*-run.json')):
        r=receipt.with_name(receipt.name.removesuffix('-run.json')+'-audit.json')
        if not r.exists():continue
        result=inspect(a.root/r.name.removesuffix('-audit.json'))
        print(r.stem,result['status'],result.get('source_resolution',{}).get('relative_volume_difference'),result['errors'])
