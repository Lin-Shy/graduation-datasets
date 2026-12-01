"""Recompute descriptive sensitivity diagnostics; never approve scientific Gold.

No time translation, pressure fit, acceptance threshold, or solver is used.
The 1000 Pa first upcrossing is an explicit diagnostic (not formal arrival).
"""
from pathlib import Path
from datetime import datetime, timezone
import csv
import math
import re
import struct
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluator.task_loader import load, dump, sha256
from evaluator.numerical_metrics import interpolate, nmse, nrmse_percent, positive_impulse
from evaluator.foam_fields import read_field
from evaluator.foam_mesh import read_mesh
from evaluator.execution_validator import final_time
from tools.audit_reference_runs import LAYOUT
from tools.check_reference_physics import scalar_values

OUT = ROOT / 'references/review/round3-numerical'
RUNS = ROOT / 'references/runs'

def pressure(path):
    with path.open(newline='', encoding='utf8') as f:
        rows = list(csv.DictReader(f))
    return {sid: ([float(r['time_s']) for r in rows if r['sensor_id'] == sid],
                  [float(r['overpressure_pa']) for r in rows if r['sensor_id'] == sid])
            for sid in sorted({r['sensor_id'] for r in rows})}

def first_crossing(t, v, level=1000.):
    for i in range(1, len(t)):
        if v[i-1] < level <= v[i]:
            return t[i-1] + (t[i]-t[i-1])*(level-v[i-1])/(v[i]-v[i-1])
    return None

def compare(group, case, other_group, other_case, label):
    a, b = RUNS/group, RUNS/other_group
    paths = [a/(case+'-pressure.csv'), b/(other_case+'-pressure.csv'),
             a/(case+'-build.json'), b/(other_case+'-build.json')]
    if not all(p.exists() for p in paths):
        return {'label': label, 'status': 'not_available'}
    ra, rb = load(a/(case+'-run.json')), load(b/(other_case+'-run.json'))
    if not (ra.get('solver_completed') and rb.get('solver_completed')):
        return {'label': label, 'status': 'incomplete_target_window'}
    ab, bb = load(paths[2]), load(paths[3])
    if ab['end_time_s'] != bb['end_time_s'] or ab['probes_m'] != bb['probes_m']:
        raise ValueError('unmatched_physical_observation_contract')
    p, q = pressure(paths[0]), pressure(paths[1])
    if p.keys() != q.keys():
        raise ValueError('sensor_identity_mismatch')
    result = {'label': label, 'status': 'descriptive_comparison_complete',
              'reference_case': (a/case).relative_to(ROOT).as_posix(), 'comparison_case': (b/other_case).relative_to(ROOT).as_posix(),
              'window_s': [0., ab['end_time_s']], 'time_shift_s': 0.,
              'formal_threshold_applied': False, 'human_review': 'pending',
              'files': [{'path':x.relative_to(ROOT).as_posix(),'sha256':sha256(x)} for x in paths],
              'arrival_definition': 'first upward crossing of fixed 1000 Pa gauge static pressure, linearly interpolated; diagnostic only',
              'impulse_definition': 'integral of max(overpressure,0) over full task observation window; not a complete first positive-phase impulse',
              'sensors': {}}
    source_a={k:v for k,v in ab.get('source',{}).items() if k!='volume_initialisation'}
    source_b={k:v for k,v in bb.get('source',{}).items() if k!='volume_initialisation'}
    result['same_nominal_source_model']=source_a==source_b
    result['declared_conserved_source_volume_m3']=[x.get('source',{}).get('volume_initialisation',{}).get('conserved_volume_m3') for x in (ab,bb)]
    if source_a!=source_b:
        raise ValueError('source_model_change_confounds_sensitivity')
    fig, axes = plt.subplots(len(p), 1, figsize=(10, 2.6*len(p)), squeeze=False)
    for index, sid in enumerate(p):
        t, v = p[sid]; u, w = q[sid]
        if t[0] != u[0] or t[-1] != u[-1] or t[-1] < ab['end_time_s']:
            raise ValueError('incomplete_window')
        z = interpolate(u, w, t)
        peak, other_peak = max(v), max(w)
        ia, ib = positive_impulse(t,v,t[0],t[-1]), positive_impulse(u,w,u[0],u[-1])
        ca, cb = first_crossing(t,v), first_crossing(u,w)
        result['sensors'][sid] = {'peak_reference_pa':peak, 'peak_comparison_pa':other_peak,
            'peak_ape_percent':100*abs(other_peak-peak)/abs(peak) if peak else None,
            'peak_time_reference_s':t[v.index(peak)], 'peak_time_comparison_s':u[w.index(other_peak)],
            'peak_time_difference_s':u[w.index(other_peak)]-t[v.index(peak)],
            'arrival_reference_s':ca, 'arrival_comparison_s':cb,
            'arrival_difference_s':cb-ca if ca is not None and cb is not None else None,
            'positive_window_impulse_reference_pa_s':ia,'positive_window_impulse_comparison_pa_s':ib,
            'positive_window_impulse_ape_percent':100*abs(ib-ia)/abs(ia) if ia else None,
            'nmse':nmse(v,z,minimum_energy=0.),
            'nrmse_percent_reference_max_abs_scale':nrmse_percent(v,z,scale=max(abs(x) for x in v)),
            'sampling_max_dt_s':[max(y-x for x,y in zip(t,t[1:])),max(y-x for x,y in zip(u,u[1:]))]}
        ax=axes[index,0]
        ax.plot([x*1000 for x in t],[x/1000 for x in v],label=case,linewidth=.9)
        ax.plot([x*1000 for x in u],[x/1000 for x in w],label=other_case,linewidth=.8,alpha=.8)
        ax.set(title=sid,xlabel='time (ms)',ylabel='gauge static pressure (kPa)'); ax.legend(); ax.grid(alpha=.25)
    fig.suptitle(label+'; no temporal fit');fig.tight_layout()
    image=OUT/(label+'.png');fig.savefig(image,dpi=160);plt.close(fig)
    result['overlay']={'path':image.relative_to(ROOT).as_posix(),'sha256':sha256(image)}
    dump(OUT/(label+'.json'),result)
    return result

def two_charge(case):
    _, folder=final_time(case)
    mesh=read_mesh(folder/'polyMesh',LAYOUT)
    initial_mesh=read_mesh(case/'0/polyMesh',LAYOUT)
    n=mesh['cell_count']; n0=initial_mesh['cell_count']
    phases={}; final_alphas=[]
    tolerance=64*sys.float_info.epsilon
    for phase in ('RDX','tnt','gas'):
        path=folder/('alpha.'+phase)
        if not path.exists(): continue
        values=scalar_values(path,n); final_alphas.append(values)
        a0=scalar_values(case/'0'/('alpha.'+phase),n0)
        occupied=[i for i,a in enumerate(a0) if a>0]
        entry={'final_min':min(values),'final_max':max(values),'strict_bounds_passed':min(values)>=0 and max(values)<=1,
               'machine_precision_screening_tolerance':tolerance,
               'within_64_binary64_epsilon_screen':min(values)>=-tolerance and max(values)<=1+tolerance,
               'out_of_bounds_cells':sum(a<0 or a>1 for a in values),
               'negative_volume_m3':math.fsum(max(-a,0)*v for a,v in zip(values,mesh['cell_volumes_m3'])),
               'excess_volume_m3':math.fsum(max(a-1,0)*v for a,v in zip(values,mesh['cell_volumes_m3'])),
               'initial_occupied_cells':len(occupied),
               'initial_support_cell_centre_bounds_m':[[min(initial_mesh['cell_centres_m'][i][j] for i in occupied) for j in range(3)],
                                                     [max(initial_mesh['cell_centres_m'][i][j] for i in occupied) for j in range(3)]] if occupied else None,
               'field_sha256':sha256(path)}
        rho_path=case/'0'/('rho.'+phase)
        if rho_path.exists():
            rho=scalar_values(rho_path,n0)
            entry['initial_actual_wedge_phase_mass_kg']=math.fsum(a*r*v for a,r,v in zip(a0,rho,initial_mesh['cell_volumes_m3']))
        phases[phase]=entry
    residuals=[abs(sum(x)-1) for x in zip(*final_alphas)]
    worst=max(range(n),key=residuals.__getitem__)
    independent={}
    for phase in phases:
        path=folder/('alpha.'+phase);raw=path.read_bytes()
        match=re.search(rb'internalField\s+nonuniform\s+List<scalar>\s+(\d+)\s*\(',raw)
        if not match or int(match[1])!=n:
            raise ValueError('independent_B03_binary_scalar_count_mismatch')
        independent[phase]=struct.unpack_from('<d',raw,match.end()+8*worst)[0]
        if independent[phase]!=scalar_values(path,n)[worst]:
            raise ValueError('independent_B03_reader_disagreement')
    source_file=OUT/'native-source/multiphaseCompressibleSystem.C'
    result={'case':case.name,'initial_cells':n0,'final_cells':n,'dynamic_topology_changed':n!=n0,
            'phases':phases,'phase_sum_max_absolute_residual':max(abs(sum(x)-1) for x in zip(*final_alphas)),
            'worst_phase_sum_cell':{'index':worst,'centre_m':mesh['cell_centres_m'][worst],
                'independent_little_endian_binary64_values':independent,'sum':sum(independent.values())},
            'same_snapshot_directory':folder.relative_to(ROOT).as_posix(),
            'independent_reader':'raw internalField count and direct struct.unpack_from at identical cell offset, without foam_fields parser',
            'phase_sum_volume_weighted_mean_absolute_residual':math.fsum(r*v for r,v in zip(residuals,mesh['cell_volumes_m3']))/mesh['volume_m3'],
            'native_source_evidence':{'path':source_file.relative_to(ROOT).as_posix(),'sha256':sha256(source_file),
                'lines':'324-349 calcAlphas clips each phase and adjusts the largest phase to 1-sum(other phases); call at288 is conditional on needUpdate, and actual execution path remains to be audited'},
            'boundary_mass_flux_integral':None,'conservation_certified':False,'scientific_acceptance':'pending',
            'tolerance_policy':'64 binary64 epsilon is a numerical roundoff screening proposal, not an approved task tolerance; no fields are clipped or rewritten.',
            'limitations':['Actual masses are finite-volume wedge-domain masses, not silently interpreted as full 3D charge mass.',
                           'No time-integrated boundary flux exists in this archive, so global phase conservation remains unevaluable.',
                           'Final remaining-phase reaction progress does not establish whole-charge conversion.']}
    dump(OUT/(case.name+'-roundoff-and-support.json'),result)
    return result

def thermal(case):
    mesh=read_mesh(case/'constant/polyMesh',LAYOUT);n=mesh['cell_count'];rows=[]
    for folder in case.iterdir():
        try:t=float(folder.name)
        except ValueError:continue
        if t<=0 or not all((folder/name).exists() for name in ('T','p','rho','alpha.c4')):continue
        fields={name:scalar_values(folder/name,n) for name in ('T','p','rho','alpha.c4')}
        i=max(range(n),key=lambda j:fields['T'][j])
        energy={}
        if all((folder/name).exists() for name in ('rhoE','U','rhoU')):
            rhoE=scalar_values(folder/'rhoE',n)
            U=read_field(folder/'U',LAYOUT)['internal']
            rhoU=read_field(folder/'rhoU',LAYOUT)['internal']
            if len(U)==3:U*=n
            if len(rhoU)==3:rhoU*=n
            if len(U)!=3*n or len(rhoU)!=3*n:raise ValueError('thermal_vector_count_mismatch')
            energies=[rhoE[j]/fields['rho'][j]-.5*sum(x*x for x in U[3*j:3*j+3]) for j in range(n)]
            energy={'rhoE_hot_J_m3':rhoE[i],'velocity_hot_m_s':U[3*i:3*i+3],
                    'internal_specific_energy_hot_J_kg':energies[i],
                    'internal_specific_energy_range_J_kg':[min(energies),max(energies)],
                    'momentum_reconstruction_max_abs_residual_kg_m2_s':max(abs(rhoU[3*j+k]-fields['rho'][j]*U[3*j+k]) for j in range(n) for k in range(3)),
                    'energy_reference_policy':'Report inferred mixture internal energy; sign alone is not an EOS-validity decision because constitutive energy zero differs.'}
            for name in ('rhoE','U','rhoU'):
                fields[name]=read_field(folder/name,LAYOUT)['internal']
        rows.append({'time_s':t,'maximum_T_K':fields['T'][i], 'hot_cell':i,
            'centre_m':mesh['cell_centres_m'][i],**{name:fields[name][i] for name in ('T','p','rho','alpha.c4')},
            'energy_diagnostic':energy,
            'files':[{'path':(folder/name).relative_to(ROOT).as_posix(),'sha256':sha256(folder/name)} for name in fields]})
    log=(case.parent/(case.name+'-logs/log.blastFoam')).read_text(errors='replace')
    dts=[float(x) for x in re.findall(r'^deltaT = (\S+)',log,re.M)]
    result={'case':case.name,'snapshots':sorted(rows,key=lambda x:x['time_s']),
            'logged_deltaT_s':{'minimum':min(dts) if dts else None,'maximum':max(dts) if dts else None,'samples':len(dts),
                              'last_10_percent_minimum':min(dts[max(0,int(.9*len(dts))):]) if dts else None,
                              'last_10_percent_maximum':max(dts[max(0,int(.9*len(dts))):]) if dts else None},
            'scientific_acceptance':'pending','limitations':['Sparse saved fields may miss transient temperature extrema.',
                'Temperature reduction under a limiter change is not an accuracy or EOS validation.',
                'A mixture ideal-gas p=rho*R*T check is not imposed on the multiphase JWL/ideal-gas model.']}
    dump(OUT/(case.name+'-thermal-history.json'),result);return result

def freefield_sampling(case):
    build=load(case.parent/(case.name+'-build.json'))
    mesh=read_mesh(case/'constant/polyMesh',LAYOUT);n=mesh['cell_count']
    centres=mesh['cell_centres_m'];axes=build['geometry']['axis_boundaries_m']
    source=build['source'];centre=source['centre_m'];radius=source['sphere_radius_m']
    alpha=scalar_values(case/'0/alpha.c4',n);rho=scalar_values(case/'0/rho.c4',n)
    probes=[]
    for sid,xyz in enumerate(build['probes_m'],1):
        distances=[sum((x-y)**2 for x,y in zip(c,xyz)) for c in centres]
        nearest=sorted(range(n),key=distances.__getitem__)[:8]
        probes.append({'sensor_id':'P'+str(sid),'position_m':xyz,
            'local_axis_cell_widths_m':[[b-a for a,b in zip(axis,axis[1:]) if a<=coordinate<=b] for axis,coordinate in zip(axes,xyz)],
            'nearest_cells':[{'index':i,'centre_m':centres[i],'distance_m':math.sqrt(distances[i]),
                              'cell_volume_m3':mesh['cell_volumes_m3'][i]} for i in nearest],
            'probe_interpolation_policy':'native point probe; nearest-centre listing diagnoses ambiguity, does not claim OpenFOAM chose this exact owner'})
    shell=[i for i,c in enumerate(centres) if any(c[j]<axes[j][1] or c[j]>axes[j][-2] for j in range(3))]
    boundary=[]
    for folder in case.iterdir():
        try:t=float(folder.name)
        except ValueError:continue
        if t<=0 or not (folder/'p').is_file():continue
        p=scalar_values(folder/'p',n);baseline=build.get('baseline_pa',101298.)
        boundary.append({'time_s':t,'outermost_cell_shell_max_absolute_p_minus_baseline_pa':max(abs(p[i]-baseline) for i in shell),
            'field_sha256':sha256(folder/'p')})
    result={'case':case.name,'cell_count':n,'source':{'radius_m':radius,'centre_m':centre,
        'occupied_cells':sum(a>0 for a in alpha),'actual_volume_m3':math.fsum(a*v for a,v in zip(alpha,mesh['cell_volumes_m3'])),
        'actual_mass_kg':math.fsum(a*r*v for a,r,v in zip(alpha,rho,mesh['cell_volumes_m3'])),
        'local_axis_cell_widths_m':[[b-a for a,b in zip(axis,axis[1:]) if a<=xyz<=b] for axis,xyz in zip(axes,centre)]},
        'probes':probes,'saved_outer_shell_pressure_diagnostics':sorted(boundary,key=lambda r:r['time_s']),
        'outer_shell_cells':len(shell),'limitations':['Cell-volume/source conservation does not establish shock-front resolution.',
            'A point on a grid face has several nearby cells; native owner/patch lookup needs independent reconstruction.',
            'Saved outer-shell fields can reveal a boundary disturbance, but cannot exclude unsaved transients or replace domain enlargement.'],
        'scientific_acceptance':'pending'}
    dump(OUT/(case.name+'-sampling-and-boundary.json'),result);return result

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    comparisons=[]
    for args in [('20261022-conservative','A10','20261022-a10-time','A10-time-half','A10-time-half'),
                 ('20261022-conservative','A10','20261022-conservative','A10-fine','A10-coarse-fine'),
                 ('20261022-conservative','A10-fine','20261022-a10-finer-v2','A10-finer','A10-fine-finer'),
                 ('20261022-freefield','B01-1','20261022-freefield-recovery','B01-1-fine','B01-coarse-fine'),
                 ('20261022-conservative','A01','20261022-a01-recovery','A01-fine','A01-coarse-fine')]:
        comparisons.append(compare(*args))
    phases=[two_charge(RUNS/'20261022-v1'/name) for name in ('B03-parent','B03-1','B03-2')]
    thermals=[thermal(RUNS/group/name) for group,name in
              [('20261022-fixed-b10','B10-1'),('20261022-b10-stability','B10-1-minmod')]]
    freefields=[freefield_sampling(RUNS/group/name) for group,name in
                [('20261022-freefield','B01-1'),('20261022-freefield-recovery','B01-1-fine')]]
    candidates=[]
    for p in sorted(RUNS.glob('*/*-audit.json')):
        a=load(p)
        if 'case' not in a:
            continue
        candidates.append({'group':p.parent.name,'case':a['case'],'solver_completed':a.get('solver_completed'),
                           'engineering_checks_passed':a.get('engineering_checks_passed'),
                           'observed_time_s':a.get('observed_time_s'),'target_time_s':a.get('target_time_s'),
                           'errors':a.get('errors'),'audit_path':p.relative_to(ROOT).as_posix(),'audit_sha256':sha256(p)})
    dump(OUT/'scientific-summary.json',{'captured_utc':datetime.now(timezone.utc).isoformat(),
        'comparisons':comparisons,'two_charge_diagnostics':phases,'thermal_diagnostics':thermals,'freefield_diagnostics':freefields,
        'run_candidates':candidates,'new_solver_computations':0,'scientific_approvals':0,
        'script_sha256':sha256(Path(__file__))})
    progress=load(ROOT/'docs/construction_progress.json')
    task_rows=[]
    for row in progress['tasks']:
        audits=[];physics=[]
        for evidence in row.get('evidence',[]):
            path=ROOT/evidence['path']
            if not path.is_file():continue
            if path.name.endswith('-audit.json'):
                value=load(path)
                if value.get('case')==row['task_id']:
                    audits.append({'path':path.relative_to(ROOT).as_posix(),'sha256':sha256(path),
                                   'solver_completed':value.get('solver_completed'),
                                   'observed_time_s':value.get('observed_time_s'),
                                   'target_time_s':value.get('target_time_s'),
                                   'engineering_checks_passed':value.get('engineering_checks_passed'),
                                   'mesh_ok':value.get('mesh_ok'),'fields':value.get('fields'),
                                   'sensors':value.get('sensors')})
            if path.name.endswith(('-physics.json','-wedge-physics.json','-two-charge-physics.json')):
                physics.append({'path':path.relative_to(ROOT).as_posix(),'sha256':sha256(path)})
        task_rows.append({'task_id':row['task_id'],'gold_generated':row.get('gold_generated'),
            'gold_validated':False,'human_scientific_review':'pending','formal_thresholds_frozen':False,
            'audit_evidence':audits,'physical_diagnostics':physics,'remaining_checks':row.get('blocked_reasons',[])})
    dump(OUT/'task-scientific-status.json',{'task_count':len(task_rows),'tasks':task_rows,
        'scope':'Current task selection from construction_progress.json, excluding superseded parents/repeats/diagnostics from Gold coverage',
        'progress_sha256':sha256(ROOT/'docs/construction_progress.json')})
    dump(OUT/'review-manifest.json',{'captured_utc':datetime.now(timezone.utc).isoformat(),
        'files':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)} for p in sorted(OUT.rglob('*'))
                 if p.is_file() and p.name!='review-manifest.json' and not p.name.endswith('.log')],
        'policy':'Snapshots retain their own capture time. Running solver dispatch and ended partial runs are not complete Gold.'})
    print('comparisons',[(x['label'],x['status']) for x in comparisons]);print('audits',len(candidates))

if __name__=='__main__':main()
