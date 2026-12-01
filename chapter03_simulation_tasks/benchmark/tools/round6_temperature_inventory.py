"""Inspect every existing task's saved native thermal states with actual mesh weights."""
from pathlib import Path
import math,re,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.foam_mesh import read_mesh
from evaluator.foam_fields import read_field
from evaluator.temperature_applicability import temperature_diagnostic
from tools.check_reference_physics import scalar_values
from tools.audit_reference_runs import LAYOUT
OUT=ROOT/'references/review/round6/temperature';OUT.mkdir(exist_ok=True)
def proof(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)}
native=ROOT/'references/review/round6/native-trace-build/native/twoPhaseFluidBlastThermo.C'
rows=[]
for tp in sorted((ROOT/'tasks').glob('*/task.yaml')):
    task=load(tp);tid=tp.parent.name;g=load(ROOT/task['reference']['gold_manifest']);row={'task_id':tid,'official_gold_status':g['status'],'saved_states':[],'human_approval':'pending'}
    bp=g.get('candidate_input',{}).get('build_record',{}).get('path')
    if not bp:
        row['status']='No original material-bound runnable reference; do not invent thermal applicability.';dump(OUT/(tid+'.json'),row);rows.append(row);continue
    build=load(ROOT/bp);case=ROOT/g['case_directory'] if g.get('case_directory') else ROOT/'references/runs/20261022-fixed-b10'/tid
    if not case.exists():row['status']='no_native_field_case';dump(OUT/(tid+'.json'),row);rows.append(row);continue
    # The two-phase solver stores alpha1 only at construction; alpha2 is
    # generated as 1-alpha1. Do not mistake that storage convention for a
    # single-phase material or zero-density ambient air.
    phase_text=(case/'constant/phaseProperties').read_text()
    match=re.search(r'\bphases\s*\(([^()]*)\)',phase_text)
    if not match:raise ValueError('native_phase_list_missing:'+tid)
    phases=match[1].split();row['phases']=phases
    common_c4=sorted(phases)==['air','c4'];row['common_C4_model']=common_c4
    if common_c4:
        model={'temperature_field':'T','representation':'shared_mixture','phases':phases,'implicit_second_phase_complement':True,'source_evidence':[proof(native),proof(case/'constant/phaseProperties')],
            'model_applicability_approved':False,'phase_density_scope':'Individual rho.phase in absent phase cells is not itself a physical density observable. T is a shared mixture field and cannot use an absent-phase exemption.',
            'upper_EOS_temperature_range':'not independently established'}
        mp=OUT/(tid+'-model.json');dump(mp,model)
        dump(OUT/(tid+'-policy-proposal.json'),{'task_id':tid,'adopted_in_original_contract':False,'model_binding':proof(mp),
            'temperature_checks':[{'field':'T','model_binding':proof(mp),'minimum_exclusive':0.}],
            'legacy_contract':proof(ROOT/task['private_contract']),
            'scope':'Diagnostic opt-in proposal only. It preserves physically meaningful mixture-temperature failures. No upper cutoff is fitted, removed from the original contract, or scientifically accepted.'})
    times=[]
    for d in case.iterdir():
        try:t=float(d.name)
        except ValueError:continue
        if d.is_dir() and (d/'T').exists():times.append((t,d))
    for t,d in sorted(times):
        meshes=[(-1.,case/'constant/polyMesh')]+[(a,p/'polyMesh') for a,p in times if a<=t and (p/'polyMesh').is_dir()]
        mesh=read_mesh(max(meshes,key=lambda x:x[0])[1],LAYOUT);n=mesh['cell_count']
        T=scalar_values(d/'T',n);rho=scalar_values(d/'rho',n) if (d/'rho').exists() else None
        if rho is None:
            alpha=[]
            for phase in phases:
                if (d/('alpha.'+phase)).exists():alpha.append(scalar_values(d/('alpha.'+phase),n))
                elif len(phases)==2 and len(alpha)==1:alpha.append([1-a for a in alpha[0]])
                else:raise ValueError('missing_native_phase_fraction:'+phase)
            prho=[scalar_values(d/('rho.'+p),n) for p in phases]
            rho=[math.fsum(a[i]*r[i] for a,r in zip(alpha,prho)) for i in range(n)]
        diagnostic=temperature_diagnostic(T,rho,mesh['cell_volumes_m3'],representation='shared_mixture')
        for k in ('lower_bound_indices','upper_bound_indices'):diagnostic.pop(k)
        imax=max(range(n),key=T.__getitem__);sample={'cell':imax,'position_m':mesh['cell_centres_m'][imax],'T_K':T[imax],'rho_kg_m3':rho[imax],'volume_m3':mesh['cell_volumes_m3'][imax]}
        files=[proof(d/'T')]
        for field in ['p',*[x+'.'+p for p in phases for x in ('alpha','rho','lambda')]]:
            if (d/field).exists():sample[field]=scalar_values(d/field,n)[imax];files.append(proof(d/field))
        if (d/'rhoE').exists():
            conserved=scalar_values(d/'rhoE',n);u=read_field(d/'U',LAYOUT)['internal'];u=u*n if len(u)==3 else u
            sample['specific_internal_energy_J_kg']=conserved[imax]/rho[imax]-.5*sum(x*x for x in u[3*imax:3*imax+3]);files.extend([proof(d/'rhoE'),proof(d/'U')])
        if common_c4:
            sample['C4_mass_fraction']=sample['alpha.c4']*sample['rho.c4']/rho[imax]
            if 'alpha.air' not in sample:sample['alpha.air']=1-sample['alpha.c4'];sample['alpha.air_scope']='Native two-phase implicit complement of alpha.c4.'
        row['saved_states'].append({'time_s':t,'diagnostic':diagnostic,'maximum_temperature_cell':sample,'files':files})
    row['nonpositive_T_observed_in_saved_states']=any(r['diagnostic']['nonpositive_or_lower_bound_cells'] for r in row['saved_states'])
    early=ROOT/'references/review/round5/priority-physics'/(tid+'.json')
    row['early_step_temperature_evidence']=proof(early) if early.exists() else None
    row['nonpositive_T_observed_in_short_matched_input_screen']=load(early).get('nonpositive_temperature_detected') if early.exists() else None
    row['maximum_saved_T_K']=max((r['diagnostic']['meaningful_maximum_K'] for r in row['saved_states']),default=None)
    row['scope']='Saved internal cells, not all RK stages or boundary states. A positive saved minimum does not exclude an early transient failure. High T is reported with mixture density/composition/energy; a valid EOS range still requires evidence.'
    dump(OUT/(tid+'.json'),row);rows.append(row);print(tid,len(row['saved_states']),row['maximum_saved_T_K'],flush=True)
dump(OUT/'index.json',{'tasks':[{'task_id':r['task_id'],'evidence':proof(OUT/(r['task_id']+'.json')),'common_C4_model':r.get('common_C4_model'),
    'nonpositive_T_saved':r.get('nonpositive_T_observed_in_saved_states'),'nonpositive_T_early_screen':r.get('nonpositive_T_observed_in_short_matched_input_screen'),'maximum_saved_T_K':r.get('maximum_saved_T_K')} for r in rows],
    'scientific_approval':'pending','original_contracts_modified':False,'C4_field_semantics':'Shared mixture T; no phase-alpha exemption is applicable to T.'})
