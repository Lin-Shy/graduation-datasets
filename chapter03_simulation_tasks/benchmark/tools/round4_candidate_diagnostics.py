"""Inspect every current complete candidate; preserve old diagnostics and runs."""
from pathlib import Path
import sys
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluator.task_loader import tasks, load, dump, sha256
from evaluator.execution_validator import final_time
from evaluator.foam_mesh import read_mesh
from evaluator.phase_closure import phase_closure
from evaluator.physical_validator import validate_initial_phase_mass
from tools.check_reference_physics import inspect
from tools.check_wedge_physics import inspect as inspect_wedge
from tools.check_two_charge_physics import inspect as inspect_two_charge
from tools.audit_reference_runs import LAYOUT


def main():
    out=ROOT/'references/review/round4/candidates'
    out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for task in tasks():
        tid=task['id'];gold=load(ROOT/task['reference']['gold_manifest'])
        case=ROOT/gold['case_directory'] if gold.get('case_directory') else None
        if case is None or not case.is_dir():
            rows.append({'task_id':tid,'status':'no_current_complete_candidate'});continue
        output=out/(tid+'-physics.json')
        adapter=inspect_two_charge if tid.startswith('B03') else inspect_wedge if tid=='A03' or tid.startswith('B07') else inspect
        result=adapter(case,output_path=output)
        _,final=final_time(case)
        mesh_path=next((p for p in (final/'polyMesh',case/'constant/polyMesh',case/'0/polyMesh') if p.is_dir()),None)
        record={'task_id':tid,'case':case.relative_to(ROOT).as_posix(),
                'input_manifest_sha256':sha256(case.parent/(case.name+'-build.json')),
                'physics':{'path':output.relative_to(ROOT).as_posix(),'sha256':sha256(output)},
                'physics_status':result.get('status','specialist_diagnostics_complete'),
                'physics_errors':result.get('errors',[])}
        contract=load(ROOT/task['private_contract'])
        rules=contract.get('initial_phase_mass_constraints',[])
        if rules:
            mass_errors=validate_initial_phase_mass(case,rules,LAYOUT)
            record['source_mass_support']={'status':'passed' if not mass_errors else 'failed',
                'errors':mass_errors,'contract':{'path':task['private_contract'],'sha256':sha256(ROOT/task['private_contract'])},
                'basis':'Independent actual alpha*rho*cell-volume integration, density and wholly interior/exterior source-cell support; partial-cell fractions still require mesh sensitivity.'}
        else:
            record['source_mass_support']={'status':'specialist_evidence_pending_scientific_limits',
                'reason':'Wedge/dynamic diagnostics report actual masses/support; no independently approved source-error acceptance limit.'}
        if not tid.startswith('B03'):
            record['phase_closure_applicability']='not_independently_observable: native twoPhaseCompressibleSystem sets alpha2=1-alpha1; alpha.air not saved'
            record['independent_checks']='Use stored alpha.c4 bounds and mass/support; do not fabricate a measured second-phase closure.'
            rows.append(record)
            print(tid,record['physics_status'],flush=True)
            dump(out/'index.json',{'captured_utc':datetime.now(timezone.utc).isoformat(),'tasks':rows})
            continue
        try:
            mesh=read_mesh(mesh_path,LAYOUT)
            phases=['RDX','tnt','gas'] if tid.startswith('B03') else ['c4','air']
            closure=phase_closure(final,phases,mesh['cell_count'],LAYOUT)
            closure['same_snapshot_directory']=final.relative_to(ROOT).as_posix()
            closure['actual_mesh_directory']=mesh_path.relative_to(ROOT).as_posix()
            closure['field_hashes']=[{'path':(final/('alpha.'+p)).relative_to(ROOT).as_posix(),
                                    'sha256':sha256(final/('alpha.'+p))} for p in phases]
            dump(out/(tid+'-phase-closure.json'),closure)
            record['phase_closure']={'path':(out/(tid+'-phase-closure.json')).relative_to(ROOT).as_posix(),
                                     'sha256':sha256(out/(tid+'-phase-closure.json'))}
            record['maximum_absolute_phase_closure_residual']=closure['maximum_absolute_residual']
        except (OSError,ValueError,KeyError,TypeError) as e:
            record['phase_closure_error']=str(e)
        rows.append(record)
        print(tid,record['physics_status'],record.get('maximum_absolute_phase_closure_residual'),flush=True)
        dump(out/'index.json',{'captured_utc':datetime.now(timezone.utc).isoformat(),'tasks':rows,
             'meaning':'Actual static/dynamic/wedge adapter outcomes, no solver run or scientific approval.'})


if __name__=='__main__':
    main()
