"""Capture round6 metadata and immutable evidence boundaries once."""
from pathlib import Path
from datetime import datetime,timezone
import sys,tarfile,subprocess
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
out=ROOT/'references/review/round6';out.mkdir(exist_ok=True)
if (out/'baseline.json').exists():raise SystemExit('existing_round6_baseline_refused')
files=sorted(p for d in ('tasks','references/gold','references/contracts','splits','docs','evaluator','tools','tests','schemas') for p in (ROOT/d).rglob('*') if p.is_file() and p.suffix in ('.json','.yaml','.md','.txt','.csv','.py') and '__pycache__' not in p.parts)
with tarfile.open(out/'baseline-metadata.tar.gz','w:gz') as tar:
    for p in files:tar.add(p,arcname=p.relative_to(ROOT).as_posix(),recursive=False)
stable=sorted(p for d in ('references/construction','references/experiments','sources/downloaded','sources/round5','public','parent_cases') for p in (ROOT/d).rglob('*') if p.is_file())
native={}
for receipt in (ROOT/'references/runs').glob('*/*-run.json'):
    case=receipt.parent/receipt.name.removesuffix('-run.json')
    for row in load(receipt).get('output_files',[]):
        key=(case/row['path']).relative_to(ROOT).as_posix()
        if key in native and native[key]['sha256']!=row['sha256']:raise ValueError('conflicting_native_receipt')
        native[key]={'path':key,'sha256':row['sha256']}
dump(out/'baseline-native-output-manifest.json',{'files':list(native.values()),'source':'existing native run receipts; actual byte verification recorded separately'})
dump(out/'baseline.json',{'captured_utc':datetime.now(timezone.utc).isoformat(),
    'metadata':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)} for p in files],
    'immutable_source_input_and_digitization':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)} for p in stable],
    'baseline_archive_sha256':sha256(out/'baseline-metadata.tar.gz'),
    'shared_design_sha256':sha256(ROOT.parents[2]/'graduation-thesis-materials/graduation-research/chapters/chapter03.md')})
(out/'git-status-start.txt').write_bytes(subprocess.run(['git','status','--short'],cwd=ROOT,capture_output=True).stdout)
print('round6 baseline',len(files),'metadata',len(stable),'immutable files',len(native),'native bindings')
