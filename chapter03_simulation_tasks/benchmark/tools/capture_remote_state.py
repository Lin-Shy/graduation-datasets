"""Archive a real read-only resource/queue snapshot and existing operator receipts."""
from pathlib import Path
import json
import shlex
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,sha256

out=ROOT.parents[2]/'graduation-experiment-results/chapter3_end_to_end_evaluation/benchmark_build_v1_20261022'
out.mkdir(parents=True,exist_ok=True);base='/home/agent/principia/benchmark-build'
command=['ssh','yan_yun_agent','/data/miniconda3/bin/python3',base+'/inspect_reference_progress.py']
p=subprocess.run(command,capture_output=True)
(out/'remote-progress.stdout.log').write_bytes(p.stdout);(out/'remote-progress.stderr.log').write_bytes(p.stderr)
if p.returncode:raise SystemExit(p.returncode)
names=['continuation-progress.json','fixed-author-pool-state.json','fixed-author-pool-dispatch.json',
       'a10-sensitivity-dispatch.json','continuation-20261022-b07-recovery/recovery-dispatch.json',
       'continuation-20261022-v2/reallocated-tail.json','continuation-20261022-historical/parent-budget-queue-guard.json',
       'isolation-v11-lifecycle/lifecycle-receipt.json','lifecycle-monitor-replacement.json',
       'lifecycle-monitor-replacement-2.json','lifecycle-queue-dispatch.json','freefield-recovery-queue.json',
       'continuation-20261022-freefield-recovery/recovery-dispatch.json']
names+=['a01-recovery-queue.json','a01-recovery-monitor-result.json',
        'continuation-20261022-a01-recovery/recovery-dispatch.json','lifecycle-available-slot-dispatch.json',
        'lifecycle-v12-dispatch.json','lifecycle-v13-dispatch.json','lifecycle-v14-dispatch.json',
        'isolation-v14-lifecycle/lifecycle-receipt.json','b10-stability-queue.json','B10-1-checkpoint-diagnostic.json']
names+=['continuation-20261022-a10-finer-v2/recovery-dispatch.json',
        'continuation-20261022-a10-finer-v2/A10-finer-initial-geometry.json']
script='from pathlib import Path;import json; b=Path('+repr(base)+');print(json.dumps([s for s in '+repr(names)+' if (b/s).is_file()]))'
available=json.loads(subprocess.check_output(['ssh','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',script])]))
files=[]
for name in available:
    target=out/Path(name)
    target.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run(['scp','-q','yan_yun_agent:'+base+'/'+name,str(target)],check=True)
    files.append({'remote':base+'/'+name,'archive_file':target.relative_to(out).as_posix(),'sha256':sha256(target)})
dump(out/'remote-state-manifest.json',{'files':files,'snapshot_command':command,
    'archive_path_policy':'Preserve full remote-relative paths; never flatten equal basenames from different runs.',
    'note':'Files not yet created are not completion evidence. Long-budget recovery/sensitivity jobs are bounded and logged separately.'})
print('archived real state files:',len(files))
