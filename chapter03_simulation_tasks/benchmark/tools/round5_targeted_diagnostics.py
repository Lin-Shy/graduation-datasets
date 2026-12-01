"""New actual-mesh/saved-field diagnosis, with no retuning or replacement."""
from pathlib import Path
from datetime import datetime,timezone
import json,math,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.foam_mesh import read_mesh
from evaluator.foam_fields import read_field
from tools.check_reference_physics import scalar_values
from tools.audit_reference_runs import LAYOUT
OUT=ROOT/'references/review/round5/targeted'
def proof(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)}

def segment_box_interval(start,end,lo,hi):
    lower,upper=0.,1.
    for a,b,c,d in zip(start,end,lo,hi):
        delta=b-a
        if delta==0:
            if not c<a<d:return None
            continue
        u,v=sorted(((c-a)/delta,(d-a)/delta));lower=max(lower,u);upper=min(upper,v)
        if lower>=upper:return None
    return [lower,upper] if max(lower,0)<min(upper,1) else None

def source_and_probe_support():
    jobs=[('A01','20261022-conservative','A01'),('A01','20261022-a01-recovery','A01-fine'),
          ('B01-1','20261022-freefield','B01-1'),('B01-1','20261022-freefield-recovery','B01-1-fine'),
          ('A10','20261022-conservative','A10'),('A10','20261022-conservative','A10-fine'),
          ('A10','20261022-a10-time','A10-time-half')]
    rows=[]
    for task,group,name in jobs:
        case=ROOT/'references/runs'/group/name;b=load(case.parent/(name+'-build.json'))
        mesh=read_mesh(case/'constant/polyMesh',LAYOUT);n=mesh['cell_count']
        a=scalar_values(case/'0/alpha.c4',n);r=scalar_values(case/'0/rho.c4',n)
        selected=[i for i,x in enumerate(a) if x>0]
        volume=math.fsum(a[i]*mesh['cell_volumes_m3'][i] for i in selected)
        mass=math.fsum(a[i]*r[i]*mesh['cell_volumes_m3'][i] for i in selected)
        source_centre=b['source']['centre_m'];geometry=b['geometry'];axes=geometry['axis_boundaries_m']
        moment=0.
        for i in selected:
            c=mesh['cell_centres_m'][i]
            widths=[next(hi-lo for lo,hi in zip(axis,axis[1:]) if lo<c[q]<hi) for q,axis in enumerate(axes)]
            moment+=a[i]*r[i]*mesh['cell_volumes_m3'][i]*(math.dist(c,source_centre)**2+sum(w*w/12 for w in widths))
        radius=b['source']['sphere_radius_m'];sphere_second_moment=3*radius**2/5
        outside=math.fsum(a[i]*(1-a[i])*r[i]*mesh['cell_volumes_m3'][i] for i in selected)
        sensor=[]
        for sid,point in enumerate(b['probes_m'],1):
            intervals=[[(lo,hi) for lo,hi in zip(axis,axis[1:]) if lo<=point[q]<=hi] for q,axis in enumerate(axes)]
            source_distance=math.dist(point,source_centre)
            candidates=[i for i,c in enumerate(mesh['cell_centres_m']) if all(min(abs(c[q]-point[q]),1e9)<=max(hi-lo for lo,hi in intervals[q])/2+1e-9 for q in range(3))]
            sensor.append({'sensor_id':'P'+str(sid),'position_m':point,'source_distance_m':source_distance,
                'source_radius_distance_ratio':b['source']['sphere_radius_m']/source_distance,
                'containing_axis_intervals_m':intervals,'adjacent_cell_indices':candidates,
                'adjacent_initial_alpha_c4':[a[i] for i in candidates],
                'direct_source_centre_line_blocked_by_obstacles':[{'obstacle_index':j,'segment_fraction_interval':intersection}
                    for j,(lo,hi) in enumerate(geometry['obstacles_m'])
                    if (intersection:=segment_box_interval(source_centre,point,lo,hi)) is not None],
                'interpretation':'CellPoint interpolation near a discontinuity can change with the mesh. These are adjacent control-volume centres, not interpolation weights or a pressure correction.'})
        rows.append({'task_id':task,'case':case.relative_to(ROOT).as_posix(),'actual_cells':n,
            'initial_C4_mass_kg':mass,'actual_C4_volume_m3':volume,'source_nonzero_cells':len(selected),
            'mixed_source_cells':sum(0<a[i]<1 for i in selected),'source_support_volume_m3':math.fsum(mesh['cell_volumes_m3'][i] for i in selected),
            'piecewise_constant_FV_source':{'mean_square_radius_m2':moment/mass,
                'sharp_uniform_sphere_mean_square_radius_m2':sphere_second_moment,
                'relative_second_moment_difference':moment/mass/sphere_second_moment-1,
                'estimated_outside_mass_using_constructed_fraction_as_geometric_coverage_kg':outside,
                'estimated_outside_mass_fraction':outside/mass,
                'basis':'Each cell contains spatially uniform alpha*rho. The second moment includes exact Cartesian-cell width^2/12 variance. alpha*(1-alpha)*rho*V is only a spreading indicator estimated by interpreting the constructor depth4 quadrature/conservative-correction fractions as geometric coverage; it is not an independent exact sphere/cell intersection. No physical mixing or unique pressure-error cause is inferred.'},
            'source_volume_weighted_centroid_m':[math.fsum(a[i]*mesh['cell_volumes_m3'][i]*mesh['cell_centres_m'][i][q] for i in selected)/volume for q in range(3)],
            'sensors':sensor,'files':[proof(case.parent/(name+'-build.json')),proof(case/'0/alpha.c4'),proof(case/'constant/polyMesh/owner')],
            'conclusion':'Equal nominal mass is necessary, but does not establish convergence of finite-source pressure or source support. No grid is promoted to truth.'})
    dump(OUT/'source-and-probe-support.json',{'captured_utc':datetime.now(timezone.utc).isoformat(),'cases':rows})

def thermal_energy():
    jobs=[('20261022-fixed-b10','B10-1',.0018),('20261022-b10-stability','B10-1-minmod',.003)]
    rows=[]
    for group,name,t in jobs:
        case=ROOT/'references/runs'/group/name;folder=next(p for p in case.iterdir() if p.name!='0' and p.is_dir() and _time(p.name)==t)
        mesh=read_mesh(case/'constant/polyMesh',LAYOUT);n=mesh['cell_count']
        fields={f:scalar_values(folder/f,n) for f in ('T','p','rho','rhoE','alpha.c4','lambda.c4','rho.c4','rho.air')}
        velocity=read_field(folder/'U',LAYOUT)['internal']
        if len(velocity)==3:velocity=velocity*n
        if len(velocity)!=3*n:raise ValueError('vector_layout')
        hot=max(range(n),key=lambda i:fields['T'][i]);v=velocity[3*hot:3*hot+3]
        rho=fields['rho'][hot];kinetic=.5*rho*math.fsum(x*x for x in v);internal=fields['rhoE'][hot]-kinetic
        residuals=[fields['rho'][i]-(fields['alpha.c4'][i]*fields['rho.c4'][i]+(1-fields['alpha.c4'][i])*fields['rho.air'][i]) for i in range(n)]
        rows.append({'case':case.relative_to(ROOT).as_posix(),'time_s':t,'hot_cell_index':hot,'hot_cell_position_m':mesh['cell_centres_m'][hot],
            'hot_cell_values':{f:values[hot] for f,values in fields.items()},'velocity_m_s':v,
            'kinetic_energy_density_J_m3':kinetic,'internal_energy_density_J_m3':internal,
            'specific_internal_energy_J_kg':internal/rho,
            'specific_internal_energy_divided_by_T_J_kg_K':internal/rho/fields['T'][hot],
            'mixture_density_identity_max_absolute_residual_kg_m3':max(abs(x) for x in residuals),
            'total_cells':n,'cells_above_10000K_diagnostic_only':sum(x>10000 for x in fields['T']),
            'files':[proof(folder/f) for f in (*fields,'U')],
            'interpretation':'An energetic low-density hot cell is not explained by positivity alone. e/T is descriptive; it is not a measured heat capacity or a pure-air EOS test in a mixed reacted cell. No temperature clipping, limiter replacement, or new success threshold.'})
    dump(OUT/'B10-internal-kinetic-energy.json',{'cases':rows,'scientific_acceptance':'pending'})

def _time(name):
    try:return float(name)
    except ValueError:return None
if __name__=='__main__':source_and_probe_support();thermal_energy();print(OUT)
