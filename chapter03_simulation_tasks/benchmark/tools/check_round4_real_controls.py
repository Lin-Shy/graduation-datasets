"""Actual B03 phase-closure and B07 checkpoint controls; no solver invocation."""
from pathlib import Path
import copy
import argparse
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.foam_mesh import read_mesh
from evaluator.phase_closure import validate_phase_closure
from evaluator.physical_validator import validate_physical
from evaluator.restart_lineage import verify_operator_restart
from tools.audit_reference_runs import LAYOUT


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output-directory',type=Path,default=ROOT/'docs/validation/round4-real-controls');args=parser.parse_args()
    out=args.output_directory;out.mkdir(parents=True,exist_ok=True)
    results=[]
    bindings=[]
    for name in ('B03-1','B03-2'):
        case=ROOT/'references/runs/20261022-v1'/name
        final=case/'0.0005';initial=case/'0'
        files=[p for directory in (initial,final) for p in directory.rglob('*') if p.is_file()]
        before={p.relative_to(case).as_posix():sha256(p) for p in files}
        rule={'phases':['RDX','tnt','gas'],'maximum_absolute_residual':0.,
              'rationale':'Exact partition identity for this positive/negative software control only, not a scientific task tolerance.'}
        n0=read_mesh(initial/'polyMesh',LAYOUT)['cell_count'];nf=read_mesh(final/'polyMesh',LAYOUT)['cell_count']
        positive=validate_phase_closure(initial,rule,LAYOUT,actual_cell_count=n0)
        negative=validate_phase_closure(final,rule,LAYOUT,actual_cell_count=nf)
        contract=copy.deepcopy(load(ROOT/'references/contracts'/(name+'.yaml')))
        contract['phase_closure']=rule
        physical=validate_physical(case,contract)
        unchanged=before=={p.relative_to(case).as_posix():sha256(p) for p in files}
        results.append({'task_id':name,'initial_positive':positive,'final_negative':negative,
                        'actual_dynamic_mesh_P_errors':physical,'original_fields_unchanged':unchanged,
                        'passed':positive==[] and negative==['phase_closure_residual_exceeded'] and
                           'phase_closure_residual_exceeded' in physical and unchanged})
        bindings.extend({'path':(case/rel).relative_to(ROOT).as_posix(),'sha256':digest} for rel,digest in before.items())
    case=ROOT/'references/runs/20261022-b07-round3-1/B07-1'
    lineage=verify_operator_restart(case,load(ROOT/'references/construction/20261022-historical/B07-1-build.json'),
                                    ROOT/'references/runs/20261022-b07-recovery/B07-1')
    results.append({'task_id':'B07-1','restart_errors':lineage,'passed':lineage==[]})
    dump(out/'report.json',{'results':results,'passed':all(r['passed'] for r in results),'field_bindings':bindings,
         'meaning':'Real component controls only; zero closure threshold is not frozen into any task or used as science acceptance.'})
    print([(r['task_id'],r['passed']) for r in results])
    return 0 if all(r['passed'] for r in results) else 1


if __name__=='__main__':raise SystemExit(main())
