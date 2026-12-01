"""Version a mutable-context provenance fix before the candidate is executed.

No solver input changes. Preserve the originally prepared build and input tar.
"""
from pathlib import Path
from datetime import datetime,timezone
import json,shlex,subprocess,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
group='20261025-advanced-author-candidates';name='A07-inspired-author-v1'
out=ROOT/'references/construction'/group;build=out/(name+'-build.json')
prior=out/(name+'-prepared-build-v1.json')
if prior.exists():raise SystemExit('existing_revision_refused')
raw=build.read_bytes();prior.write_bytes(raw);old=load(prior)
context=out/'context/A07-original-task.yaml';context.parent.mkdir(exist_ok=True)
with tarfile.open(ROOT/'references/review/round5/baseline-current.tar.gz') as tar:
    context.write_bytes(tar.extractfile('tasks/A07/task.yaml').read())
if sha256(context)!=old['source_evidence'][0]['sha256']:raise ValueError('historical_context_hash')
new={**old,'source_evidence':[{'path':context.relative_to(ROOT).as_posix(),'sha256':sha256(context)}],
     'metadata_provenance_revision':{'utc':datetime.now(timezone.utc).isoformat(),'original_build_sha256':sha256(prior),
       'reason':'Live task progress metadata is mutable; bind identical captured historical context bytes instead.',
       'solver_input_changes':False,'original_prepared_input_archive_retained':True}}
revision=out/(name+'-sourcebinding-revision.json');dump(revision,new)
base='/home/agent/principia/benchmark-build/continuation-'+group
for p in (context,revision):subprocess.run(['scp','-q',str(p),'yan_yun_agent:'+base+'/'+p.name],check=True)
code='''from pathlib import Path
import hashlib,json
r=Path(%r);name=%r;oldhash=%r
p=r/(name+'-build.json')
if (r/(name+'-run.json')).exists():raise SystemExit('execution_already_started_no_mutation')
if hashlib.sha256(p.read_bytes()).hexdigest()!=oldhash:raise SystemExit('build_changed')
context=r/'context';context.mkdir(exist_ok=True)
(r/'A07-original-task.yaml').replace(context/'A07-original-task.yaml')
(r/(name+'-prepared-build-v1.json')).write_bytes(p.read_bytes())
(r/(name+'-sourcebinding-revision.json')).replace(p)
print(json.dumps({'context_bytes_unchanged':True,'solver_input_changes':False,'prior_build_retained':True}))
'''%(base,name,sha256(prior))
result=subprocess.run(['ssh','-o','BatchMode=yes','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',code])],capture_output=True,text=True,check=True)
build.write_bytes(revision.read_bytes())
dump(ROOT/'references/review/round5/candidate-context-binding-revision.json',{'group':group,'case':name,
    'old_build':{'path':prior.relative_to(ROOT).as_posix(),'sha256':sha256(prior)},
    'new_build':{'path':build.relative_to(ROOT).as_posix(),'sha256':sha256(build)},
    'context':{'path':context.relative_to(ROOT).as_posix(),'sha256':sha256(context)},'remote_receipt':json.loads(result.stdout)})
print(result.stdout)
