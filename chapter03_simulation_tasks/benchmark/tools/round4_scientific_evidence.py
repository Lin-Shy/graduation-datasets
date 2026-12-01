"""New offline observations on B03 execution, B10 matched times, A03 interface.

All results are descriptive. No source field, clock, tolerance or task is changed.
"""
from pathlib import Path
from datetime import datetime,timezone
import csv
import math
import statistics
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.foam_mesh import read_mesh
from evaluator.phase_closure import phase_closure
from tools.check_reference_physics import scalar_values
from tools.audit_reference_runs import LAYOUT

OUT=ROOT/'references/review/round4/science'


def proof(path):return {'path':path.relative_to(ROOT).as_posix(),'sha256':sha256(path)}


def b03():
    native=ROOT/'references/review/round4/native-source'
    paths=[native/'applications/solvers/blastFoam/blastFoam.C',
           native/'src/finiteVolume/timeIntegrators/timeIntegrator/timeIntegrator.C',
           native/'src/finiteVolume/timeIntegrators/timeIntegrator/timeIntegrator.H',
           native/'src/compressibleSystem/multiphaseCompressibleSystem/multiphaseCompressibleSystem.C']
    rows=[]
    for name in ('B03-1','B03-2'):
        case=ROOT/'references/runs/20261022-v1'/name
        history=[]
        for directory in sorted(case.iterdir()):
            try:t=float(directory.name)
            except ValueError:continue
            if not directory.is_dir() or not (directory/'alpha.gas').is_file():continue
            mesh_path=directory/'polyMesh'
            if not mesh_path.is_dir():
                history.append({'time_s':t,'status':'mesh_for_snapshot_not_saved_no_topology_guess'});continue
            mesh=read_mesh(mesh_path,LAYOUT)
            result=phase_closure(directory,['RDX','tnt','gas'],mesh['cell_count'],LAYOUT)
            result.update(time_s=t,actual_mesh=proof(mesh_path/'owner'),
                          fields=[proof(directory/('alpha.'+p)) for p in ('RDX','tnt','gas')])
            history.append(result)
        fvmodels=[str(p.relative_to(case)) for p in case.rglob('*') if p.name in ('fvModels','fvConstraints','fvOptions')]
        flux=[str(p.relative_to(case)) for p in case.rglob('*') if p.is_file() and p.name.startswith('alphaRhoPhi')]
        log=case.parent/(name+'-logs/log.blastFoam')
        messages=[{'line':i,'text':line} for i,line in enumerate(log.read_text(errors='replace').splitlines(),1)
                  if any(s in line for s in ('Selecting multiphase','Selecting dynamic','Selecting timeIntegrator','Selecting fvModel','Selecting fvConstraint','No fvModel','No fvConstraint'))]
        initial_mesh=read_mesh(case/'0/polyMesh',LAYOUT);n=initial_mesh['cell_count']
        supports={}
        for phase in ('RDX','tnt'):
            alpha=scalar_values(case/'0'/('alpha.'+phase),n)
            density=scalar_values(case/'0'/('rho.'+phase),n)
            selected=[i for i,a in enumerate(alpha) if a>0]
            cy=.65 if name=='B03-1' else .55
            def inside(point):
                x,y,z=point
                return x*x+(y-cy)**2+z*z<=.05**2 if phase=='RDX' else .01<=y<=.5 and x*x+z*z<=.05**2
            outside=[i for i in selected if not inside(initial_mesh['cell_centres_m'][i])]
            mass=math.fsum(a*r*v for a,r,v in zip(alpha,density,initial_mesh['cell_volumes_m3']))
            supports[phase]={'actual_initial_wedge_mass_kg':mass,'nominal_angle_degrees':10.,
                'finite_volume_mass_times_36_kg':mass*36,'axisymmetric_revolution_mass_kg':mass*2*math.pi/math.sin(math.radians(10)),
                'occupied_cells':len(selected),'occupied_centres_outside_declared_region':len(outside),
                'occupied_initial_density_range_kg_m3':[min(density[i] for i in selected),max(density[i] for i in selected)],
                'declared_region':{'kind':'sphere','centre_m':[0,cy,0],'radius_m':.05} if phase=='RDX' else
                                  {'kind':'cylinder','axis_endpoints_m':[[0,.01,0],[0,.5,0]],'radius_m':.05},
                'scope':'Centroid occupancy follows sphereToCell/cylinderToCell selection; it does not prove subcell-volume resolution, material calibration, or mass conservation.'}
        rows.append({'task_id':name,'saved_phase_closure_history':history,'saved_model_configurations':fvmodels,
                     'initial_phase_support_and_mass':supports,
                     'source_regions':proof(case/'system/setFieldsDict'),
                     'saved_native_phase_mass_flux_files':flux,'log_evidence':proof(log),'relevant_messages':messages,
                     'open_boundary_phase_mass_integral':{'status':'not_evaluable',
                       'reason':'Native per-phase mass flux at each integration stage is not saved. Sparse phi/volume fields do not reconstruct RK-weighted alphaRhoPhi boundary transport.'}})
    dump(OUT/'B03-execution-and-closure.json',{'tasks':rows,'native_sources':[proof(p) for p in paths],
        'verified_source_order':['blastFoam: refineMesh then mesh.update then integrate then runTime.write',
          'timeIntegrator: postUpdateAll after RK stages',
          'needSolve tests solveFields membership, populated from fvModels.addSupFields and fvConstraints.constrainedFields',
          'multiphase postUpdate calls calcAlphas only if an alpha needSolve is true; fvSolution diagonal solver declarations alone do not make needSolve true'],
        'inference':'Absence of saved fvModels/fvConstraints and no alpha model messages is consistent with skipped conditional closure. Runtime solveFields/needUpdate was not instrumented; this is not a demonstrated unique cause or a proven fix.',
        'remaining':['instrument actual needUpdate and dynamic remap before/after closure in a separate versioned control',
                     'record native RK-stage per-phase boundary mass flux for future conservation validation'],
        'scientific_acceptance':'pending'})


def b10():
    cases=[ROOT/'references/runs/20261022-fixed-b10/B10-1',
           ROOT/'references/runs/20261022-b10-stability/B10-1-minmod']
    times=[]
    for case in cases:
        times.append({float(p.name):p for p in case.iterdir() if p.is_dir() and (p/'T').is_file() and p.name!='0'})
    rows=[]
    mesh=read_mesh(cases[0]/'constant/polyMesh',LAYOUT);n=mesh['cell_count']
    other=read_mesh(cases[1]/'constant/polyMesh',LAYOUT)
    if mesh['cell_centres_m']!=other['cell_centres_m']:raise ValueError('thermal_mesh_identity')
    for t in sorted(times[0].keys() & times[1].keys()):
        data=[{field:scalar_values(mapping[t]/field,n) for field in ('T','p','rho','alpha.c4','rhoE')}
              for mapping in times]
        indices={max(range(n),key=lambda i:fields['T'][i]) for fields in data}
        points=[]
        for i in sorted(indices):
            points.append({'cell_index':i,'centre_m':mesh['cell_centres_m'][i],
                           'original':{k:v[i] for k,v in data[0].items()},
                           'minmod_diagnostic':{k:v[i] for k,v in data[1].items()}})
        rows.append({'time_s':t,'same_cell_observations_at_union_of_both_temperature_maxima':points,
                     'files':[proof(mapping[t]/field) for mapping in times for field in data[0]]})
    phase=[proof(case/'constant/phaseProperties') for case in cases]
    dump(OUT/'B10-matched-time-thermal.json',{'common_saved_times':rows,'phase_properties':phase,
        'same_EOS_and_energy_reference_dictionary':phase[0]['sha256']==phase[1]['sha256'],
        'numerics':[proof(case/'system/fvSchemes') for case in cases],
        'comparison_scope':'Same physical time and identical actual cell indices, original versus distinct Minmod diagnostic; no original-target Gold substitution.',
        'remaining':'Low-density heating remains. Cell positivity and temperature reduction do not validate the EOS, caloric assumptions, energy transport or shock accuracy.',
        'scientific_acceptance':'pending'})


def a03():
    base=ROOT/'references/experiments/mendeley-zv7y78twd9-v2'
    rows=[]
    for path in sorted((base/'raw').glob('C4_20g*.txt')):
        lines=path.read_text().splitlines();header=next(i for i,line in enumerate(lines) if line.startswith('Time\t'))
        names=lines[header].split('\t');data=[dict(zip(names,map(float,line.split()))) for line in lines[header+2:] if line.strip()]
        times=[r['Time'] for r in data]
        channels={}
        for name in ('Pi02','Pi03','Pi04'):
            values=[r[name]*100000 for r in data]
            tail=[r[name]*100000 for r in data if r['Time']>=.035]
            channels[name]={'first_recorded_value_pa':values[0],
                'last_5ms_median_pa':statistics.median(tail),
                'full_recorded_range_pa':[min(values),max(values)],
                'baseline_subtracted':False,'physical_zero_verified':False}
        trigger=[r['Triggr'] for r in data];i=min(range(1,len(trigger)),key=lambda i:trigger[i]-trigger[i-1])
        rows.append({'trial':path.name,'raw':proof(path),'samples':len(data),'recorded_window_s':[times[0],times[-1]],
            'dt_range_s':[min(b-a for a,b in zip(times,times[1:])),max(b-a for a,b in zip(times,times[1:]))],
            'channels':channels,'trigger':{'first_value_V':trigger[0],'range_V':[min(trigger),max(trigger)],
                'largest_negative_adjacent_step_interval_s':[times[i-1],times[i]],
                'interpretation':'Diagnostic channel feature only, not independently calibrated ignition time.'}})
    wedge=load(ROOT/'references/review/round4/candidates/A03-physics.json')
    dump(OUT/'A03-experiment-interface.json',{'trials':rows,'wedge_source':wedge['source_resolution'],
        'mass_definitions':{'nominal_C4_kg':.020,'fixed_author_cap_equivalent_C4_kg':.002,'nominal_numerical_total_kg':.022,
             'actual_wedge_mass_kg':wedge['source_resolution']['actual_wedge_phase_mass_kg'],
             'scaled_finite_volume_mass_kg':wedge['source_resolution']['actual_initial_C4_mass_kg'],
             'axisymmetric_revolution_mass_kg':wedge['source_resolution']['axisymmetric_revolution_mass_kg']},
        'pressure_scale_conversion':'All Bar channels times 100000 Pa, no empirical baseline removal.',
        'formal_metrics':{'NRMSE':'not_evaluable','absolute_arrival':'not_evaluable','complete_positive_impulse':'not_evaluable'},
        'remaining':['Independent ignition/DAQ trigger timing relation','instrument pressure zero and channel calibration',
                     'fixed cap-equivalent source assumption versus experimental source','JWLS versus current Murnaghan/JWL model and rigid wall assumptions'],
        'no_time_shift_or_baseline_fitted':True})


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    b03();b10();a03()
    print('B03, B10 and A03 evidence written',flush=True)
