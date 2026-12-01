"""Phase-aware temperature constraints; a shared mixture T is never phase-masked.

Explicit opt-in contracts bind the temperature representation to a hashed model
record. Existing contracts retain their original bounds. Model applicability and
unobserved times remain separate scientific questions.
"""
from __future__ import annotations
import math
from pathlib import Path
from .task_loader import load,safe_path,sha256
from .foam_fields import read_field


def temperature_diagnostic(values,density,volumes,*,representation,alpha=None,residual_alpha=None,minimum_exclusive=0.,maximum=None):
    n=len(volumes)
    def expand(a,name):
        if a is None:raise ValueError('missing_'+name)
        a=list(a)*n if len(a)==1 else list(a)
        if len(a)!=n or any(not math.isfinite(v) for v in a):raise ValueError('invalid_'+name+'_data')
        return a
    t=expand(values,'temperature');rho=expand(density,'density');v=expand(volumes,'volume')
    if any(x<=0 for x in v):raise ValueError('invalid_cell_volume')
    if not math.isfinite(minimum_exclusive) or maximum is not None and (not math.isfinite(maximum) or maximum<=minimum_exclusive):raise ValueError('invalid_temperature_bounds')
    if representation=='shared_mixture':
        if alpha is not None or residual_alpha is not None:raise ValueError('shared_temperature_cannot_be_phase_masked')
        active=[True]*n;fraction=[1.]*n
    elif representation=='phase_temperature':
        if residual_alpha is None or not math.isfinite(residual_alpha) or not 0<=residual_alpha<1:raise ValueError('invalid_model_residual_alpha')
        fraction=expand(alpha,'phase_fraction')
        if any(a<0 or a>1 for a in fraction):raise ValueError('invalid_phase_fraction_bounds')
        active=[a>residual_alpha for a in fraction]
    else:raise ValueError('unknown_temperature_representation')
    badrho=[i for i in range(n) if active[i] and rho[i]<=0]
    low=[i for i in range(n) if active[i] and t[i]<=minimum_exclusive]
    high=[i for i in range(n) if active[i] and maximum is not None and t[i]>maximum]
    selected=[i for i in range(n) if active[i]]
    def mass(indices):return math.fsum(fraction[i]*max(rho[i],0)*v[i] for i in indices)
    return {'representation':representation,'active_cells':len(selected),'inactive_cells':n-len(selected),
        'meaningful_minimum_K':min((t[i] for i in selected),default=None),'meaningful_maximum_K':max((t[i] for i in selected),default=None),
        'nonpositive_or_lower_bound_cells':len(low),'upper_bound_cells':len(high),'invalid_active_density_cells':len(badrho),
        'active_mass_kg':mass(selected),'lower_bound_affected_mass_kg':mass(low),'upper_bound_affected_mass_kg':mass(high),
        'lower_bound_indices':low,'upper_bound_indices':high,'sampled_state_constraint_passed':not(low or high or badrho),
        'upper_temperature_applicability_established':maximum is not None,
        'scope':'Sampled internal-cell constraints only; an absent justified EOS upper range is not a scientific pass.'}


def validate_temperature_rules(case,contract):
    """Return errors; do not infer transient validity from final positive T."""
    errors=[];root=Path(__file__).resolve().parents[1];layout=contract.get('binary_layout')
    for rule in contract.get('temperature_checks',[]):
        name=rule.get('field','?')
        try:
            binding=rule['model_binding'];p=safe_path(root,binding['path'])
            if sha256(p)!=binding['sha256']:raise ValueError('temperature_model_binding_hash')
            model=load(p)
            if model['temperature_field']!=name:raise ValueError('temperature_field_model_mismatch')
            representation=model['representation']
            if name=='T' and representation!='shared_mixture':raise ValueError('shared_T_phase_mask_forbidden')
            if representation=='phase_temperature' and name!='T.'+model['phase']:raise ValueError('phase_temperature_identity')
            if not model.get('source_evidence'):raise ValueError('temperature_model_evidence_missing')
            for ref in model['source_evidence']:
                if sha256(safe_path(root,ref['path']))!=ref['sha256']:raise ValueError('temperature_source_hash')
            # No universal high-temperature cutoff is supplied by this module.
            if 'maximum' in rule:
                basis=rule.get('upper_limit_basis')
                if not isinstance(basis,dict) or sha256(safe_path(root,basis['path']))!=basis['sha256']:raise ValueError('temperature_upper_limit_basis_missing_or_changed')
            from .foam_mesh import read_mesh
            times=[]
            for d in case.iterdir():
                try:t=float(d.name)
                except ValueError:continue
                if d.is_dir():times.append((t,d))
            if not times:raise ValueError('no_temperature_samples')
            for time,folder in sorted(times):
                meshes=[(-1.,safe_path(case,'constant/polyMesh'))]+[(t,d/'polyMesh') for t,d in times if t<=time and (d/'polyMesh').is_dir()]
                mesh=read_mesh(max(meshes,key=lambda x:x[0])[1],layout)
                f=read_field(safe_path(folder,name),layout)
                if f['dimensions']!=[0,0,0,1,0,0,0]:raise ValueError('temperature_dimensions')
                density_name='rho' if representation=='shared_mixture' else 'rho.'+model['phase']
                density_path=safe_path(folder,density_name)
                if density_path.exists():
                    density=read_field(density_path,layout)['internal']
                elif representation=='shared_mixture' and time==0:
                    # Native rho is constructed by the solver; the initialized
                    # source at 0 is represented by alpha.phase and rho.phase.
                    density=[0.]*mesh['cell_count']
                    previous_alpha=None
                    for index,phase in enumerate(model['phases']):
                        ap=safe_path(folder,'alpha.'+phase)
                        if ap.exists():a=read_field(ap,layout)['internal']
                        elif index==1 and len(model['phases'])==2 and model.get('implicit_second_phase_complement') is True and previous_alpha is not None:a=[1-x for x in previous_alpha]
                        else:raise ValueError('missing_initial_phase_fraction')
                        r=read_field(safe_path(folder,'rho.'+phase),layout)['internal']
                        a=a*mesh['cell_count'] if len(a)==1 else a;r=r*mesh['cell_count'] if len(r)==1 else r
                        if len(a)!=len(density) or len(r)!=len(density):raise ValueError('initial_mixture_density_count')
                        density=[x+y*z for x,y,z in zip(density,a,r)]
                        previous_alpha=a
                else:raise ValueError('missing_temperature_density')
                alpha=None;residual=None
                if representation=='phase_temperature':
                    alpha=read_field(safe_path(folder,'alpha.'+model['phase']),layout)['internal'];residual=model['residual_alpha']
                result=temperature_diagnostic(f['internal'],density,mesh['cell_volumes_m3'],representation=representation,
                    alpha=alpha,residual_alpha=residual,minimum_exclusive=rule.get('minimum_exclusive',0.),maximum=rule.get('maximum'))
                if not result['sampled_state_constraint_passed']:errors.append('temperature_constraint:'+name+':'+folder.name)
        except (OSError,KeyError,ValueError,TypeError) as error:errors.append('temperature_policy:'+name+':'+str(error))
    return errors
