"""Actual dynamic-mesh phase mass/reaction diagnostics for B03."""
from pathlib import Path
import argparse
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.foam_mesh import read_mesh
from evaluator.foam_fields import read_field
from evaluator.execution_validator import final_time
from tools.audit_reference_runs import LAYOUT


def values(path,n):
    v=read_field(path,LAYOUT)['internal']
    if len(v)==1:return v*n
    if len(v)!=n:raise ValueError('phase_field_mesh_count_mismatch')
    return v


def inspect(case, *, output_path=None):
    actual_time,folder=final_time(case);mesh=read_mesh(folder/'polyMesh',LAYOUT)
    n=mesh['cell_count'];v=mesh['cell_volumes_m3'];phases={}
    for phase in ('RDX','tnt'):
        alpha=values(folder/('alpha.'+phase),n);rho=values(folder/('rho.'+phase),n);reaction=values(folder/('lambda.'+phase),n)
        if any(not 0<=x<=1 for x in reaction):raise ValueError('reaction_progress_out_of_bounds')
        mass=sum(a*r*volume for a,r,volume in zip(alpha,rho,v))
        reacted=sum(a*r*volume*lam for a,r,volume,lam in zip(alpha,rho,v,reaction))
        phases[phase]={'phase_mass_kg_at_final_time':mass,'reacted_phase_mass_kg':reacted,
            'alpha_minimum':min(alpha),'alpha_maximum':max(alpha),
            'strict_alpha_bounds_passed':min(alpha)>=0 and max(alpha)<=1,
            'mass_weighted_reaction_progress':reacted/mass if mass else None,
            'activation_occurred':reacted>0,'lambda_minimum':min(reaction),'lambda_maximum':max(reaction)}
    initial=case/'0';initial_mesh=read_mesh(initial/'polyMesh',LAYOUT)
    for phase in phases:
        a=values(initial/('alpha.'+phase),initial_mesh['cell_count'])
        rho=values(initial/('rho.'+phase),initial_mesh['cell_count'])
        initial_mass=sum(x*r*v for x,r,v in zip(a,rho,initial_mesh['cell_volumes_m3']))
        phases[phase]['actual_initial_phase_mass_kg']=initial_mass
        phases[phase]['domain_phase_mass_change_fraction']=(phases[phase]['phase_mass_kg_at_final_time']-initial_mass)/initial_mass
        phases[phase]['mass_change_interpretation']='Open-boundary flux is not integrated; do not treat remaining-phase reaction fraction as whole-charge conversion.'
    result={'kind':'actual_dynamic_mesh_two_charge_diagnostic','case':case.relative_to(ROOT).as_posix(),
        'observed_time_s':actual_time,'cell_count':n,'wedge_domain_volume_m3':mesh['volume_m3'],
        'phases':phases,'both_sources_activated':all(p['activation_occurred'] for p in phases.values()),
        'strict_phase_bounds_passed':all(p['strict_alpha_bounds_passed'] for p in phases.values()),
        'input_record_sha256':sha256(case.parent/(case.name+'-build.json')),
        'limitations':['Reaction activation is not detonation-kinetics calibration.',
            'Open-boundary phase mass flux is not integrated; final phase mass is not labelled a conservation proof.',
            'Original upstream TNT coefficients are illustrative; human science review remains pending.']}
    dump(output_path or case.parent/(case.name+'-two-charge-physics.json'),result);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args()
    for receipt in sorted(a.root.glob('B03*-run.json')):
        if load(receipt).get('solver_completed'):
            r=inspect((a.root/receipt.name.removesuffix('-run.json')).resolve())
            print(r['case'],r['phases'],r['both_sources_activated'])
