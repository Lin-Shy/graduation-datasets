"""Actual construction preflights and targeted controls, without Gold promotion."""
from pathlib import Path
import csv,math,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.foam_mesh import read_mesh
from evaluator.foam_fields import read_field,read_internal_volume_scalar
from evaluator.phase_closure import phase_closure
from evaluator.output_validator import read_probe
from evaluator.numerical_metrics import positive_impulse
from tools.check_reference_physics import scalar_values
from tools.audit_reference_runs import LAYOUT
OUT=ROOT/'references/review/round5/special';OUT.mkdir(exist_ok=True)
def proof(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)}
def ended(group,name):
    root=ROOT/'references/runs'/group;p=root/(name+'-run.json')
    return root/name if p.exists() and load(p).get('completed_utc') else None
def times(case):
    result=[]
    for p in case.iterdir():
        try:t=float(p.name)
        except ValueError:continue
        if p.is_dir():result.append((t,p))
    return sorted(result)
def advanced():
    rows=[]
    for task in ('A04','A07'):
        name=task+'-inspired-author-v1';case=ended('20261025-advanced-author-candidates',name)
        if case is None:continue
        b=load(case.parent/(name+'-build.json'));run=load(case.parent/(name+'-run.json'))
        log=case.parent/(name+'-logs/log.checkMesh')
        success=[c['argv'] for c in run['commands']]==[['blockMesh'],['setFields'],['checkMesh']] and all(c['exit_code']==0 and not c['timed_out'] for c in run['commands']) and 'Mesh OK.' in log.read_text()
        row={'candidate_id':name,'official_task_id':task,'mesh_preflight_passed':success,'gold_generated':False,
            'official_task_replacement':False,'experiment_comparison_eligible':False,
            'actual_construction_family':'author-c4-cartesian-20261022','eligible_for_dev_training':False,
            'files':[proof(case.parent/(name+'-run.json')),proof(case.parent/(name+'-build.json')),proof(log)]}
        if success:
            mesh=read_mesh(case/'constant/polyMesh',LAYOUT);n=mesh['cell_count'];a=scalar_values(case/'0/alpha.c4',n);rho=scalar_values(case/'0/rho.c4',n)
            mass=math.fsum(x*r*v for x,r,v in zip(a,rho,mesh['cell_volumes_m3']))
            geom=b['geometry'];axes=geom['axis_boundaries_m']
            expected={tuple(round((axes[q][cell[q]]+axes[q][cell[q]+1])/2,9) for q in range(3)) for cell in geom['mesh_report']['fluid_blocks']}
            actual={tuple(round(x,9) for x in p) for p in mesh['cell_centres_m']}
            row.update(actual_cells=n,actual_geometry_matches_input=len(expected)==n and expected==actual,
                actual_initial_source_mass_kg=mass,declared_author_source_mass_kg=b['source']['author_mass_kg'],
                relative_source_mass_difference=(mass-b['source']['author_mass_kg'])/b['source']['author_mass_kg'],
                alpha_bounds=[min(a),max(a)],source_and_geometry_built=True,
                source_scope=b['limitations'],probe_execution_verified=False,
                note='Initial mesh/source checks only; no complete pressure window, sensitivity validation or experimental sensor mapping is claimed.')
        rows.append(row)
    dump(OUT/'advanced-preflights.json',{'candidates':rows,'official_new_complete_gold':0})
def b03():
    rows=[]
    for task in ('B03-1','B03-2'):
        name=task+'-static-initial-mesh';case=ended('20261025-b03-static-diagnostic-v2',name)
        if case is None:continue
        old=ROOT/'references/runs/20261022-v1'/task
        b=load(case.parent/(name+'-build.json'));hist=[]
        mesh=read_mesh(case/'0/polyMesh',LAYOUT)
        for t,folder in times(case):
            if not all((folder/('alpha.'+p)).is_file() for p in ('RDX','tnt','gas')):continue
            value=phase_closure(folder,['RDX','tnt','gas'],mesh['cell_count'],LAYOUT)
            row={'time_s':t,'static':value,'static_fields':[proof(folder/('alpha.'+p)) for p in ('RDX','tnt','gas')]}
            original=old/folder.name
            if all((original/('alpha.'+p)).is_file() for p in ('RDX','tnt','gas')) and (original/'polyMesh').exists():
                m=read_mesh(original/'polyMesh',LAYOUT);row['original_dynamic']=phase_closure(original,['RDX','tnt','gas'],m['cell_count'],LAYOUT)
            hist.append(row)
        same_initial=all(sha256(case/x['path'])==x['sha256'] for x in b['diagnostic']['initial_snapshot'])
        violated=any(h['time_s']>0 and h['static']['maximum_absolute_residual']>0 for h in hist)
        rows.append({'task_id':task,'initial_snapshot_byte_identical':same_initial,'history':hist,
            'run_receipt':proof(case.parent/(name+'-run.json')),
            'original_task_success':False,'AMR_necessary_for_closure_failure':False if same_initial and violated else None,
            'interpretation':'If closure also fails on the exact original initialized mesh with runtime AMR disabled, AMR is not necessary for the failure. This does not uniquely identify needUpdate, activation transport, or phase fluxes as the cause.'})
    dump(OUT/'B03-static-controls.json',{'tasks':rows,'scientific_approval':'pending'})
def a10():
    name='A10-dual-sampling';case=ended('20261025-targeted-r5',name)
    if case is None or not load(case.parent/(name+'-run.json')).get('solver_completed'):return
    b=load(case.parent/(name+'-build.json'));contract={'condition_id':b['condition_id'],'coordinate_system':'right-handed Cartesian SI m','pressure_definition':'gauge_static'}
    rows=[]
    for i,point in enumerate(b['probes_m']):
        p={'path':'postProcessing/probes/0/p','sensor_id':'P'+str(i+1),'position_m':point,'column_index':i,'input_pressure_unit':'Pa','input_pressure_definition':'absolute_static','baseline_pa':101298.,'sampling_kind':'point_static','normal':None}
        a=read_probe(case,p,contract);p['path']='postProcessing/nearestCellProbes/0/p';other=read_probe(case,p,contract)
        if a['time_s']!=other['time_s'] or a['time_s'][-1]<.003:raise ValueError('sampling_control_clock')
        peak,peak2=max(a['overpressure_pa']),max(other['overpressure_pa'])
        rows.append({'sensor_id':p['sensor_id'],'position_m':point,'cellPoint_peak_pa':peak,'nearest_cell_peak_pa':peak2,
            'peak_difference_percent_relative_to_cellPoint':100*abs(peak2-peak)/abs(peak),
            'maximum_absolute_sample_difference_pa':max(abs(x-y) for x,y in zip(a['overpressure_pa'],other['overpressure_pa']))})
    same=sha256(case/'postProcessing/probes/0/p')==sha256(ROOT/'references/runs/20261022-conservative/A10/postProcessing/probes/0/p')
    dump(OUT/'A10-dual-sampling.json',{'same_native_cellPoint_as_original_bytes':same,'sensors':rows,
        'files':[proof(case/'postProcessing/probes/0/p'),proof(case/'postProcessing/nearestCellProbes/0/p'),proof(case.parent/(name+'-build.json')),proof(case.parent/(name+'-run.json'))],
        'original_task_success':False,'interpretation':'Co-located sampling schemes on the same computed flow; no interpolation scheme is promoted to truth.'})
def thermo():
    name='B02-1-early-transient';case=ended('20261025-thermo-r5-v3',name)
    if case is None:return
    run=load(case.parent/(name+'-run.json'))
    if not (case/'constant/polyMesh/points').exists():
        dump(OUT/'B02-early-thermodynamics.json',{'status':'diagnostic_failed_before_mesh','run_receipt':proof(case.parent/(name+'-run.json')),'gold_generated':False});return
    mesh=read_mesh(case/'constant/polyMesh',LAYOUT);n=mesh['cell_count'];rows=[]
    original=ROOT/'references/runs/20261025-basic-r5-v3/B02-1-repeat/postProcessing/minimumHistory/0/volFieldValue.dat'
    original_min={float(parts[0]):float(parts[3]) for line in original.read_text().splitlines()
        if (parts:=line.split()) and not parts[0].startswith('#')}
    seed_cells=None
    for t,folder in times(case):
        if t<=0 or not all((folder/f).is_file() for f in ('rho','rhoE','T','U','p','alpha.c4','lambda.c4')):continue
        data={f:scalar_values(folder/f,n) for f in ('rho','rhoE','T','p','alpha.c4','lambda.c4')}
        for f in ('e','rho.c4','rho.air','alphaRho.c4','alphaRho.air'):
            if (folder/f).exists():data[f]=scalar_values(folder/f,n)
        if (folder/'tIgn.c4').exists():data['tIgn.c4']=read_internal_volume_scalar(folder/'tIgn.c4',LAYOUT)['internal']
        u=read_field(folder/'U',LAYOUT)['internal'];u=u*n if len(u)==3 else u
        zero=[i for i,v in enumerate(data['T']) if v<=0]
        if seed_cells is None:seed_cells=[i for i,v in enumerate(data['lambda.c4']) if v>0]
        samples=[]
        for i in zero[:5]:
            internal=data['rhoE'][i]-.5*data['rho'][i]*sum(x*x for x in u[3*i:3*i+3])
            samples.append({'cell_index':i,'position_m':mesh['cell_centres_m'][i],**{f:v[i] for f,v in data.items()},'internal_energy_density_from_conserved_state_J_m3':internal})
        burned=math.fsum(a*r*l*v for a,r,l,v in zip(data['alpha.c4'],data['rho.c4'],data['lambda.c4'],mesh['cell_volumes_m3']))
        internal_total=math.fsum((data['rhoE'][i]-.5*data['rho'][i]*sum(x*x for x in u[3*i:3*i+3]))*mesh['cell_volumes_m3'][i] for i in range(n))
        rows.append({'time_s':t,'T_min_K':min(data['T']),'cells_T_nonpositive':len(zero),'example_cells':samples,
            'C4_mass_weighted_activation_kg':burned,'domain_internal_energy_J':internal_total,
            'first_step_positive_lambda_cells':seed_cells,
            'positive_C4_mass_fully_activated_before_local_programmed_ignition_excluding_first_step_seed_cells':[
                {'cell_index':i,'lambda':data['lambda.c4'][i],'alpha_c4':data['alpha.c4'][i],'tIgn_s':data['tIgn.c4'][i]}
                for i in range(n) if i not in seed_cells and data['alpha.c4'][i]>0 and data['lambda.c4'][i]==1 and t<data.get('tIgn.c4',[0]*n)[i]],
            'original_native_Tmin_K_at_exact_same_clock':original_min.get(t),
            'Tmin_matches_original_at_exact_same_clock':original_min.get(t)==min(data['T']) if t in original_min else None,
            'files':[proof(folder/f) for f in (*data,'U')]})
    dump(OUT/'B02-early-thermodynamics.json',{'saved_steps':rows,'original_full_task_target_s':.0015,'diagnostic_target_s':1e-7,
        'diagnostic_solver_completed':run.get('solver_completed') is True,'native_original_temperature_minimum':proof(original),
        'gold_generated':False,'original_task_success':False,
        'scope':'Separate short diagnostic with per-step field writes. Native early-time axis must not be treated as byte-identical to the original adaptive-write trajectory without checking it.',
        'native_temperature_floor_source':'references/review/round5/native-sampling-thermo/capture.json'})

def b10():
    name='B10-1-timehalf';case=ended('20261025-targeted-r5',name)
    if case is None:return
    run=load(case.parent/(name+'-run.json'));mesh=read_mesh(case/'constant/polyMesh',LAYOUT);n=mesh['cell_count']
    def snapshot(folder,index=None):
        fields={f:scalar_values(folder/f,n) for f in ('T','p','rho','rhoE','alpha.c4','lambda.c4')}
        velocity=read_field(folder/'U',LAYOUT)['internal'];velocity=velocity*n if len(velocity)==3 else velocity
        if len(velocity)!=3*n:raise ValueError('B10_velocity_layout')
        i=max(range(n),key=lambda i:fields['T'][i]) if index is None else index
        rho=fields['rho'][i];kinetic=.5*rho*math.fsum(v*v for v in velocity[3*i:3*i+3])
        internal=fields['rhoE'][i]-kinetic
        return {'cell_index':i,'cell_position_m':mesh['cell_centres_m'][i],
            'values':{f:v[i] for f,v in fields.items()},'global_minimum_T_K':min(fields['T']),
            'global_maximum_T_K':max(fields['T']),'kinetic_energy_density_J_m3':kinetic,
            'internal_energy_density_J_m3':internal,'specific_internal_energy_J_kg':internal/rho if rho else None,
            'files':[proof(folder/f) for f in (*fields,'U')]}
    saved=[];same=[]
    for t,folder in times(case):
        if t<=0 or not all((folder/f).is_file() for f in ('T','p','rho','rhoE','alpha.c4','lambda.c4','U')):continue
        saved.append({'time_s':t,**snapshot(folder)})
        old=ROOT/'references/runs/20261022-fixed-b10/B10-1'/folder.name
        if all((old/f).is_file() for f in ('T','p','rho','rhoE','alpha.c4','lambda.c4','U')):
            original=snapshot(old);i=original['cell_index']
            same.append({'time_s':t,'original_hot_cell':original,'timehalf_at_same_cell':snapshot(folder,i),
                'timehalf_own_hot_cell':snapshot(folder)})
    dump(OUT/'B10-timehalf-energy.json',{'case':name,'solver_completed':run.get('solver_completed') is True,
        'original_task_success':False,'original_target_time_s':.003,'saved_native_fields':saved,
        'matched_physical_times':same,'run_receipt':proof(case.parent/(name+'-run.json')),
        'interpretation':'Fixed physical times and identical mesh-cell identities; comparison does not select a replacement configuration or a success threshold. A completed diagnostic never completes the original failed task.'})
if __name__=='__main__':advanced();b03();a10();thermo();b10();print(OUT)
