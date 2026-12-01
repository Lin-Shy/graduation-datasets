"""Verify original physical inputs/contracts/split/review bytes against round5 baseline."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=ROOT/'references/review/round5/integrity.json');p.add_argument('--verify-original-native',action='store_true');a=p.parse_args()
    baseline=ROOT/'references/review/round5';changes=[]
    original=load(baseline/'baseline-immutable-input-source-files.json')['files']
    for row in original:
        f=ROOT/row['path']
        if not f.is_file() or sha256(f)!=row['sha256']:changes.append(row['path'])
    contracts=[];physical=[];splits=[];derived=[]
    with tarfile.open(baseline/'baseline-private-contracts.tar.gz') as tar:
        for member in tar.getmembers():
            if not member.isfile() or not member.name.startswith('references/contracts/'):continue
            if sha256(ROOT/member.name)!=hashlib.sha256(tar.extractfile(member).read()).hexdigest():contracts.append(member.name)
    task_count=0
    with tarfile.open(baseline/'baseline-current.tar.gz') as tar:
        for member in tar.getmembers():
            if not member.isfile():continue
            if member.name.startswith('tasks/') and member.name.endswith('/task.yaml'):
                old=json.loads(tar.extractfile(member).read());new=load(ROOT/member.name);task_count+=1
                if old['agent_input']!=new['agent_input'] or old['runtime']!=new['runtime']:physical.append(member.name)
                if any(old.get(k)!=new.get(k) for k in ('split','source_family_id','protocol_id','parent_case_id')):splits.append(member.name)
            if member.name.startswith('splits/') and sha256(ROOT/member.name)!=hashlib.sha256(tar.extractfile(member).read()).hexdigest():
                if member.name=='splits/split_audit.json':
                    old=json.loads(tar.extractfile(member).read());new=load(ROOT/member.name)
                    if old.get('mapping_sha256')!=new.get('mapping_sha256') or not new.get('passed'):splits.append(member.name)
                    else:derived.append({'path':member.name,'reason':'Regenerated audit adds construction-family checks; official mapping_sha256 unchanged.'})
                else:splits.append(member.name)
    native={'requested':a.verify_original_native,'checked_files':0,'checked_runs':0,'changed_or_missing':[]}
    if a.verify_original_native:
        for receipt in sorted((ROOT/'references/runs').glob('20261022*/*-run.json')):
            case=receipt.parent/receipt.name.removesuffix('-run.json');run=load(receipt)
            if not case.is_dir():continue
            native['checked_runs']+=1
            for r in run.get('output_files',[]):
                f=case/r['path'];native['checked_files']+=1
                if not f.is_file() or sha256(f)!=r['sha256']:native['changed_or_missing'].append(f.relative_to(ROOT).as_posix())
    result={'captured_utc':datetime.now(timezone.utc).isoformat(),'original_source_and_initial_files_checked':len(original),
        'original_source_or_initial_changes':changes,'private_contract_changes':contracts,'official_tasks_checked':task_count,
        'physical_agent_input_or_runtime_changes':physical,'split_or_family_changes':splits,'derived_audit_updates':derived,'original_native':native,
        'passed':not(changes or contracts or physical or splits or native['changed_or_missing']) and task_count==30,
        'scope':'Gold/review/progress metadata may be updated. Original physical task input, old source/initial bytes, private contracts and split assignments must remain unchanged.'}
    dump(a.output,result);print(json.dumps({k:result[k] for k in ('passed','original_source_and_initial_files_checked','official_tasks_checked','original_native')}))
    return 0 if result['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
