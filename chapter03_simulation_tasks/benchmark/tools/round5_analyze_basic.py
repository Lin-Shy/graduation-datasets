"""Measure every completed sensitivity run; no scientific pass is inferred."""
from pathlib import Path
from datetime import datetime,timezone
import math,re,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.conservation_diagnostics import mass_balance_diagnostic
from tools.check_reference_physics import inspect
from tools import round3_numerical_review as review
from tools.prepare_round5_basic import OBS
GROUP='20261025-basic-r5-v3';OUT=ROOT/'references/review/round5/basic'
review.OUT=OUT;OUT.mkdir(parents=True,exist_ok=True)
def proof(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)}
def table(p):
    rows=[]
    for line in p.read_text().splitlines():
        if line.strip() and not line.lstrip().startswith('#'):
            row=list(map(float,line.split()))
            if not all(math.isfinite(x) for x in row):raise ValueError('nonfinite_observation')
            rows.append(row)
    if not rows or any(b[0]<=a[0] for a,b in zip(rows,rows[1:])):raise ValueError('invalid_observation_clock')
    return rows
def analyze(case):
    b=load(case.parent/(case.name+'-build.json'));run=load(case.parent/(case.name+'-run.json'))
    result={'case':case.name,'task_id':b['verification_of']['task_id'],'check':b['verification_of']['check'],
        'complete_target_window':run.get('solver_completed') is True,'files':[proof(case.parent/(case.name+'-run.json')),proof(case.parent/(case.name+'-build.json'))],
        'scientific_approval':'pending','formal_tolerance_fitted':False}
    if not result['complete_target_window']:return result
    physics=OUT/(case.name+'-physics.json');p=inspect(case,output_path=physics)
    result.update(physics=proof(physics),physics_errors=p.get('errors',[]))
    names={'mass':'massHistory','flux':'outletFlux','minimum':'minimumHistory','maximum':'maximumHistory'}
    observed={};tables={}
    for name,folder in names.items():
        path=next((case/'postProcessing'/folder).glob('0/*.dat'))
        tables[name]=table(path);result['files'].append(proof(path))
    mass,flux=tables['mass'],tables['flux']
    if [r[0] for r in mass]!=[r[0] for r in flux]:raise ValueError('native_mass_flux_clock_mismatch')
    if mass[-1][0]!=b['end_time_s']:raise ValueError('native_mass_flux_window_incomplete')
    for phase,index in (('mixture',1),('c4',2),('air',3)):
        data=mass_balance_diagnostic([r[0] for r in mass],[r[index] for r in mass],[r[index] for r in flux])
        # Retain full native tables; compact this summary without duplicating every step.
        data.pop('history');observed[phase]=data
    result['open_boundary_mass_balance']=observed
    result['mass_diagnostic_window_note']='Use the native table clock exactly, including t=0 when present; never invent missing endpoint samples.'
    fields=('p','rho','T','alpha.c4','lambda.c4')
    result['all_step_extrema']={field:{'minimum':min(r[i] for r in tables['minimum']),
        'maximum':max(r[i] for r in tables['maximum']),
        'first_minimum_time_s':min(tables['minimum'],key=lambda r:r[i])[0]} for i,field in enumerate(fields,1)}
    result['recorded_step_count']=len(mass)
    result['energy_balance']='rhoE and rhoEPhi observed, but chemical-source RK-stage energy budget is not reconstructed; no exact conservation claim.'
    if result['check']=='repeat':
        task=result['task_id'];old=ROOT/'references/runs'/('20261022-fixed-'+task[:3].lower())
        original=load(old/(task+'-build.json'))
        before={r['path']:r['sha256'] for r in original['input_files']};after={r['path']:r['sha256'] for r in b['input_files']}
        changed=sorted(k for k in before.keys()|after.keys() if before.get(k)!=after.get(k))
        same_control=(case/'system/controlDict').read_text().replace(OBS,'')==(old/task/'system/controlDict').read_text()
        original_env=load(old/(task+'-environment.json'));new_env=load(case.parent/(case.name+'-environment.json'))
        original_receipt=load(old/(task+'-run.json'))
        same_csv=sha256(old/(task+'-pressure.csv'))==sha256(case.parent/(case.name+'-pressure.csv'))
        same_native=sha256(old/task/'postProcessing/probes/0/p')==sha256(case/'postProcessing/probes/0/p')
        result['repeatability']={'changed_input_files':changed,'only_added_readonly_observers':changed==['system/controlDict'] and same_control,
            'native_pressure_bytes_identical':same_native,'pressure_csv_bytes_identical':same_csv,
            'solver_binary_identical':original_env['blastFoam']['sha256']==new_env['blastFoam']['sha256'],
            'runtime_libraries_identical':original_env['library_hashes']==new_env['library_hashes'],
            'both_build_receipts_authenticate_input_manifest':original_receipt['build_sha256']==sha256(old/(task+'-build.json')) and run['build_sha256']==sha256(case.parent/(case.name+'-build.json')),
            'basis':'Exact byte equality at the original native pressure samples; no numerical tolerance or fitted clock.'}
        r=result['repeatability'];r['status']='passed' if all(v is True for k,v in r.items() if k not in ('changed_input_files','basis')) else 'failed'
    dump(OUT/(case.name+'-observations.json'),result)
    return result

def main():
    folder=ROOT/'references/runs'/GROUP
    rows=[];comparisons=[]
    for path in sorted(folder.glob('*-run.json')):
        name=path.name.removesuffix('-run.json');case=folder/name;dest=OUT/(name+'-observations.json')
        if dest.exists() and any(r['path']==path.relative_to(ROOT).as_posix() and r['sha256']==sha256(path) for r in load(dest)['files']):row=load(dest)
        else:row=analyze(case)
        rows.append(row)
        if row['complete_target_window']:
            task=row['task_id'];label=task+'-'+row['check'];dest=OUT/(label+'.json')
            if not dest.exists():comparison=review.compare('20261022-fixed-'+task[:3].lower(),task,GROUP,name,label)
            else:comparison=load(dest)
            comparisons.append({'task_id':task,'check':row['check'],'comparison':proof(dest),'maximum_peak_ape_percent':max(v['peak_ape_percent'] for v in comparison['sensors'].values())})
    dump(OUT/'index.json',{'captured_utc':datetime.now(timezone.utc).isoformat(),'runs':rows,'comparisons':comparisons,
        'scientific_approval':'pending','exact_native_RK_conservation_proven':False,'agent_experiments':0})
    print('analyzed',len(rows),'complete',sum(r['complete_target_window'] for r in rows))
if __name__=='__main__':main()
