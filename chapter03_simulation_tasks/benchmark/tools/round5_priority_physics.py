"""Read native five-step fields for every priority Basic variant; no Gold promotion."""
from pathlib import Path
import math,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.foam_mesh import read_mesh
from evaluator.foam_fields import read_internal_volume_scalar
from tools.check_reference_physics import scalar_values
from tools.audit_reference_runs import LAYOUT
from tools.round5_analyze_basic import table
GROUP='20261025-priority-early-physics'
OUT=ROOT/'references/review/round5/priority-physics';OUT.mkdir(exist_ok=True)
def proof(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)}
rows=[]
for task in (f'B{f:02}-{v}' for f in (2,4,5,8,9) for v in (1,2)):
    name=task+'-early-physics';base=ROOT/'references/runs'/GROUP;receipt=base/(name+'-run.json')
    if not receipt.exists() or not load(receipt).get('completed_utc'):
        rows.append({'task_id':task,'status':'not_yet_collected','gold_generated':False});continue
    dest=OUT/(task+'.json')
    if dest.exists() and load(dest).get('analysis_version')==2 and load(dest).get('run_receipt',{}).get('sha256')==sha256(receipt):
        rows.append(load(dest));continue
    case=base/name;run=load(receipt);build=load(base/(name+'-build.json'))
    row={'analysis_version':2,'task_id':task,'run_receipt':proof(receipt),'build':proof(base/(name+'-build.json')),
         'short_diagnostic_completed':run.get('solver_completed') is True,
         'original_task_target_s':.0015,'diagnostic_target_s':build['end_time_s'],
         'gold_generated':False,'original_task_completed':False,'human_approval':'pending'}
    if not (case/'constant/polyMesh/points').exists():
        row['status']='failed_before_native_mesh';dump(dest,row);rows.append(row);continue
    mesh=read_mesh(case/'constant/polyMesh',LAYOUT);n=mesh['cell_count'];steps=[]
    for folder in case.iterdir():
        try:t=float(folder.name)
        except ValueError:continue
        if t<=0 or not folder.is_dir() or not all((folder/f).exists() for f in ('T','alpha.c4','rho.c4','lambda.c4')):continue
        vals={f:scalar_values(folder/f,n) for f in ('T','alpha.c4','rho.c4','lambda.c4')}
        weights=[a*r*v for a,r,v in zip(vals['alpha.c4'],vals['rho.c4'],mesh['cell_volumes_m3'])]
        activated=math.fsum(w*l for w,l in zip(weights,vals['lambda.c4']))
        ignition=read_internal_volume_scalar(folder/'tIgn.c4',LAYOUT)['internal'] if (folder/'tIgn.c4').exists() else None
        zero=[i for i,v in enumerate(vals['T']) if v<=0]
        steps.append({'time_s':t,'T_min_K':min(vals['T']),'T_max_K':max(vals['T']),
            'cells_T_nonpositive':len(zero),'C4_mass_kg':math.fsum(weights),'C4_mass_weighted_activation_kg':activated,
            'lambda_bounds':[min(vals['lambda.c4']),max(vals['lambda.c4'])],
            'example_nonpositive_temperature_cells':[{'cell_index':i,'position_m':mesh['cell_centres_m'][i],
                **{f:v[i] for f,v in vals.items()},'tIgn_s':ignition[i] if ignition else None} for i in zero[:3]],
            'files':[proof(folder/f) for f in vals]+([proof(folder/'tIgn.c4')] if ignition else [])})
    row['saved_steps']=sorted(steps,key=lambda x:x['time_s'])
    flux_path=case/'postProcessing/outletFlux/0/surfaceFieldValue.dat'
    mass_path=case/'postProcessing/massHistory/0/volFieldValue.dat'
    flux=table(flux_path);mass=table(mass_path)
    row['native_mass_and_flux_files']=[proof(flux_path),proof(mass_path)]
    row['maximum_absolute_observed_outward_C4_flux_kg_s']=max(abs(r[2]) for r in flux)
    row['native_observed_C4_domain_mass_range_kg']=[min(r[2] for r in mass),max(r[2] for r in mass)]
    row['decreasing_mass_weighted_activation_intervals']=[{'start_time_s':a['time_s'],'end_time_s':b['time_s'],
        'change_kg':b['C4_mass_weighted_activation_kg']-a['C4_mass_weighted_activation_kg']}
        for a,b in zip(row['saved_steps'],row['saved_steps'][1:]) if b['C4_mass_weighted_activation_kg']<a['C4_mass_weighted_activation_kg']]
    row['activation_budget_scope']='alpha.c4*rho.c4*lambda.c4 integrated on actual native cells; negative changes with zero observed outer C4 flux require activation/mass-transport/stage consistency investigation. Saved end-step flux is not a full RK-stage budget; no unique source-code cause is inferred.'
    negatives=any(s['cells_T_nonpositive'] for s in steps)
    row['nonpositive_temperature_detected']=negatives
    row['status']='thermodynamic_constraint_failed' if negatives else 'short_screen_only_no_full_physics_pass'
    row['interpretation']='Actual native same-model short transient. A nonpositive temperature is an objective constraint failure. Absence in five steps cannot establish physical validity over the original1.5ms window.'
    dump(dest,row);rows.append(row)
dump(OUT/'index.json',{'tasks':rows,'diagnostics_collected':sum('run_receipt' in r for r in rows),
    'nonpositive_temperature_tasks':[r['task_id'] for r in rows if r.get('nonpositive_temperature_detected')],
    'new_complete_gold':0,'new_scientific_review_ready':0})
print('priority short diagnostics',sum('run_receipt' in r for r in rows))
