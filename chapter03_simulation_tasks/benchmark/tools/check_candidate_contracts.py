"""Apply real E/O/P components to current task-matched candidates, without N/ready."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import tasks,load,dump,sha256
from evaluator.execution_validator import validate_execution
from evaluator.output_validator import validate_output
from evaluator.physical_validator import validate_physical

results=[]
for task in tasks():
    gold=load(ROOT/task['reference']['gold_manifest'])
    directory=gold.get('case_directory')
    if not directory or not gold.get('construction_run',{}).get('complete'):continue
    case=ROOT/directory;contract_path=ROOT/task['private_contract'];contract=load(contract_path)
    run_path=case.parent/(case.name+'-run.json');run=load(run_path)
    evidence={'uid':run['uid'],'commands':[dict(r,log=Path(r['log']).name) for r in run['commands']]}
    checks={'E':validate_execution(case,contract,evidence,case.parent/(case.name+'-logs')),
            'O':validate_output(case,contract)[0],'P':validate_physical(case,contract)}
    result={'task_id':task['id'],'case_directory':directory,'checks':checks,
        'components_passed':all(not errors for errors in checks.values()),
        'contract':{'path':contract_path.relative_to(ROOT).as_posix(),'sha256':sha256(contract_path)},
        'run':{'path':run_path.relative_to(ROOT).as_posix(),'sha256':sha256(run_path)},
        'scope':'Actual E/O/P component checks only. No formal C/M/N score, scientific approval or readiness inference.'}
    dump(case.parent/(case.name+'-component-audit.json'),result);results.append(result)
    print(task['id'],checks,flush=True)
dump(ROOT/'docs/candidate_component_checks.json',{'results':results,
    'validator_source_files':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)} for p in sorted((ROOT/'evaluator').glob('*.py'))],
    'warning':'Failures are retained; this is neither a model experiment nor a formal ready score.'})
