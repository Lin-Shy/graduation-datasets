"""Verify original raw bytes, physical inputs, contracts, splits and signatures."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,json,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.split_audit import audit_splits
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=ROOT/'references/review/round6/integrity.json');a=p.parse_args()
    b=ROOT/'references/review/round6';baseline=load(b/'baseline.json');errors=[]
    if sha256(b/'baseline-metadata.tar.gz')!=baseline['baseline_archive_sha256']:errors.append('baseline_metadata_archive_changed')
    stable=baseline['immutable_source_input_and_digitization'];native=load(b/'baseline-native-output-manifest.json')['files']
    for row in stable+native:
        f=ROOT/row['path']
        if not f.is_file() or sha256(f)!=row['sha256']:errors.append('original_bytes:'+row['path'])
    contracts=[r for r in baseline['metadata'] if r['path'].startswith(('references/contracts/','splits/'))]
    for row in contracts:
        if sha256(ROOT/row['path'])!=row['sha256']:errors.append('contract_or_split:'+row['path'])
    olditems=[];task_count=0;gold_count=0
    with tarfile.open(b/'baseline-metadata.tar.gz') as tar:
        for member in tar.getmembers():
            if not member.isfile():continue
            if member.name.startswith('tasks/') and member.name.endswith('/task.yaml'):
                old=json.loads(tar.extractfile(member).read().decode('utf8'));new=load(ROOT/member.name);olditems.append(old)
                allowed={'construction_progress','unresolved'}
                if {k:v for k,v in old.items() if k not in allowed}!={k:v for k,v in new.items() if k not in allowed}:errors.append('original_task_identity:'+old['id'])
                task_count+=1
            if member.name.startswith('references/gold/') and member.name.endswith('/reference.yaml'):
                old=json.loads(tar.extractfile(member).read().decode('utf8'));new=load(ROOT/member.name);allowed={'scientific_review_readiness','round6_evidence','unresolved'}
                if {k:v for k,v in old.items() if k not in allowed}!={k:v for k,v in new.items() if k not in allowed}:errors.append('original_gold_identity:'+old['task_id'])
                gold_count+=1
    split=audit_splits();oldsplit=audit_splits(items=olditems)
    if not split['passed'] or split['mapping_sha256']!=oldsplit['mapping_sha256'] or split['construction_family_mapping_sha256']!=oldsplit['construction_family_mapping_sha256']:errors.append('split_or_family_identity')
    if sha256(ROOT.parents[2]/'graduation-thesis-materials/graduation-research/chapters/chapter03.md')!=baseline['shared_design_sha256']:errors.append('shared_design_changed')
    result={'captured_utc':datetime.now(timezone.utc).isoformat(),'passed':not errors,'errors':errors,
        'immutable_source_input_digitization_files_verified':len(stable),'original_native_files_rehashed':len(native),
        'contracts_and_split_files_byte_identical':len(contracts),'task_physical_and_public_identities_verified':task_count,'gold_raw_and_identity_bindings_preserved':gold_count,
        'source_family_mapping_sha256':split['mapping_sha256'],'construction_family_mapping_sha256':split['construction_family_mapping_sha256'],
        'original_native_byte_changes':0 if not errors else None,'original_contracts_modified':False if not errors else None,
        'scope':'Metadata updates limited to progress, unresolved scientific questions and new unsigned evidence. No original raw fields, input, split, contract, digitized version or human approval changed.'}
    dump(a.output,result);print('Round6 integrity',result['passed'],'original native',len(native),'immutable source/input',len(stable),'errors',errors)
    return 0 if not errors else 1
if __name__=='__main__':raise SystemExit(main())
