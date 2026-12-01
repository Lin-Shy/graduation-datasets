"""Capture complete software acceptance commands, output and test XML."""
from datetime import datetime,timezone
from pathlib import Path
import json
import shutil
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,sha256

out=ROOT.parents[2]/'graduation-experiment-results/chapter3_end_to_end_evaluation/benchmark_build_v1_20261022'
out.mkdir(parents=True,exist_ok=True);records=[]
commands=[('unit-tests',[sys.executable,'-m','pytest','tests','-q','--junitxml='+str(out/'unit-tests.xml')],0),
    ('compile',[sys.executable,'-m','compileall','-q','evaluator','tools','tests'],0),
    ('static-audit',[sys.executable,'-m','evaluator.cli','audit','--output',str(out/'static-audit.json')],0),
    ('report',[sys.executable,'-m','evaluator.cli','report'],0),
    ('release-gate',[sys.executable,'-m','evaluator.cli','audit','--require-ready','--output',str(out/'release-gate.json')],2),
    ('construction-acceptance',[sys.executable,'tools/acceptance.py','--output-directory',str(out)],0)]
for name,argv,expected in commands:
    started=datetime.now(timezone.utc).isoformat()
    p=subprocess.run(argv,cwd=ROOT,capture_output=True)
    stdout=out/(name+'.stdout.log');stderr=out/(name+'.stderr.log')
    stdout.write_bytes(p.stdout);stderr.write_bytes(p.stderr)
    record={'name':name,'argv':argv,'started_utc':started,'finished_utc':datetime.now(timezone.utc).isoformat(),
        'exit_code':p.returncode,'expected_exit_code':expected,'passed':p.returncode==expected,
        'stdout':stdout.name,'stdout_sha256':sha256(stdout),'stderr':stderr.name,'stderr_sha256':sha256(stderr)}
    records.append(record);print(name,p.returncode,'expected',expected,flush=True)
dump(out/'software-verification.json',{'commands':records,'passed':all(r['passed'] for r in records),
    'warning':'Expected release-gate failure is separately recorded; no checks are skipped and no task is promoted.'})
for name in ('isolation-receipt-v14.json','isolation-v14-log.checkMesh','isolation-dynamic-v14.json',
             'isolation-runtime-libraries-v14.json','isolation-lifecycle-v14.json',
             'isolation-v11-preparation-failure.json','isolation-lifecycle-v12.json','isolation-lifecycle-v13.json',
             'isolation-attempt-v6.json','isolation-dynamic-attempt-v2.json','isolation-dynamic-attempt-v9.json','real-component-controls.json',
             'candidate_component_checks.json','B10-1-checkpoint-diagnostic.json',
             'construction_progress.json','reference_run_inventory.json','semantic_changes_20261022.json'):
    shutil.copyfile(ROOT/'docs'/name,out/name)
raise SystemExit(0 if all(r['passed'] for r in records) else 1)
