"""Distinct execution attempts, original inputs and native runtime bytes retained."""
import datetime,hashlib,json,shutil,subprocess
from pathlib import Path
B=Path(__file__).resolve().parents[1]
P=B/'supplementary_simulations/20261105'
L=P/'runtime_execution/local_docker_20261106'
IMAGE='sha256:73d01a4ae53cd9dd3b052731c1f6a4725838fcfadd280e5e06b861646b71807f'
ROOT='/data/chapter3-agent-development/supplement-20261105'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf8')
def run(a):
 p=subprocess.run(a,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=180)
 assert p.returncode==0,(a,p.stdout,p.stderr)
 return p.stdout.strip()
def admission(rows,original_ids,erdc_id):
 current=sum(r['CPU_limit'] for r in rows)
 # ERDC's separate observer may restore original three quotas from3 to4.
 # Reserve that future increase now, so asynchronous restoration cannot oversubscribe.
 projected=sum(max(r['CPU_limit'],4) if r['container_id'] in original_ids else r['CPU_limit'] for r in rows if r['container_id']!=erdc_id)
 positive=all(r['CPU_limit']>0 for r in rows)
 return {'active_rows':rows,'current_CPU_limit':current,'pending_CPU_limit':3,
  'projected_CPU_after_ERDC_terminal_and_original_quota_restore':projected+3,
  'maximum_total_CPU_limit':12,'maximum_physical_containers':4,
  'can_launch':positive and len(rows)<4 and current+3<=12 and projected+3<=12}

def capacity_snapshot():
 ids=run(['docker','ps','--filter','label=chapter3.local_campaign=20261106','--format','{{.ID}}']).splitlines()
 rows=[]
 for cid in ids:
  obj=json.loads(run(['docker','inspect',cid]))[0]
  assert obj['State']['Running'] and obj['Config']['Labels'].get('chapter3.phase')=='physical'
  rows.append({'container_id':obj['Id'],'CPU_limit':obj['HostConfig']['NanoCpus']/1e9})
 originals={read(L/'cases'/key/'physical_container.json')['container_id'] for key in ['beyer-local2','denny-local2','a04-flat-local2']}
 erdc=read(P/'runtime_execution/erdc_local_fullbudget_20261106/cases/erdc-fullbudget-local1/physical_container.json')['container_id']
 return admission(rows,originals,erdc)

def launch(key):
 assert key=='a04-edge-local1','Only the original unstarted, validated edge case may be dispatched'
 base,attempt=key.rsplit('-local',1);out=L/'cases'/key;out.mkdir(exist_ok=True)
 assert not(out/'physical_container.json').exists(),'Existing attempt refused'
 ancestor=L/'cases'/base;v=read(ancestor/'validation_container.json');m=read(ancestor/'remote_queue_migration.json')
 assert v['state']=='native_validation_passed_no_physical_solver'
 assert not m['original_physical_attempt_started'] and m['after_service']['ActiveState']in['inactive','failed']
 assert m['specification_sha256']==v['specification_sha256']
 proof=read(L/'native_startup_preflight_v4c.json');handle=read(L/'preflight_v4c_container.json')
 assert proof['passed']and handle['passed']and handle['image_id']==IMAGE
 assert handle['proof_sha256']==sha(L/'native_startup_preflight_v4c.json')
 row=next(r for r in proof['cases']if r['case_id']==v['case_id']);assert row['passed']and row['exit_code']==0
 if attempt=='2':
  old=read(ancestor/'physical_container.json');oldstate=json.loads(run(['docker','inspect',old['container_id']]))[0]['State']
  assert not oldstate['Running']and oldstate['Pid']==0
  failed=read(ancestor/'latest_terminal_run_receipt.json');assert failed['finished_at']and not failed['completed']
  assert read(L/'controller_status.json')['jobs'][base]['state']=='collected_verified_review_ready'
 capacity=capacity_snapshot()
 assert capacity['can_launch'],'No validated 3-CPU slot within present and restoration budgets'
 assert shutil.disk_usage('C:/').free>8*1024**3
 source=P/v['case_id'];spec=read(source/'specification.json');assert sha(source/'specification.json')==v['specification_sha256']
 paths={'specification.json','start.sh'}|{r['path']for r in spec['package_code']}
 for folder in ['case','sources']:paths.update(f.relative_to(source).as_posix()for f in(source/folder).rglob('*')if f.is_file())
 files=[{'path':p,'sha256':sha(source/p)}for p in sorted(paths)]
 for r in spec['package_code']:assert sha(source/r['path'])==r['sha256']
 target=ROOT+'/'+v['case_id']+'-local'+attempt
 receipt={'kind':'distinct_execution_attempt_same_frozen_case','case_id':v['case_id'],'key':key,'base_key':base,
  'image_id':IMAGE,'volume':v['volume'],'package_path':target,'specification_sha256':v['specification_sha256'],
  'native_validation_receipt_sha256':v['validation_receipt_sha256'],'remote_queue_migration_sha256':sha(ancestor/'remote_queue_migration.json'),
  'full_solver_zero_time_proof_sha256':sha(L/'native_startup_preflight_v4c.json'),
  'original_solver_sha256':'b306f434185a85a6effcfa2ed5972ae6ed6220657b8747d9b4ab978f89668e00',
  'existing_generic_JWL_cache_sha256':'d54bb85ac29981c7d7e99f3021f92776cd4883484d82df260a7e1d5acf92e3dd',
  'copied_original_input_files':files,'full_window_s':spec['comparison']['window_s'],'local_attempt_number':int(attempt),
  'previous_attempt_preserved':attempt=='2','fixed_case_physics_changed':False,'solver_source_or_binary_modified':False,
  'MPI_ranks':4,'CPU_limit':3,'resource_capacity_before_launch':capacity,'memory_limit_GiB':4,'network':'none','restart_policy':'no',
  'target_OS':'Ubuntu22.04 glibc2.35, DockerDesktop WSL2','remote_OS':'CentOS8',
  'cross_platform_bitwise_reproducibility_claimed':False,'human_admission_changed':False,'Gold_approved':False,
  'created_at_UTC':datetime.datetime.now(datetime.timezone.utc).isoformat()}
 save(out/'local_execution_environment.log',receipt)
 script='''import hashlib,json,os,shutil\nfrom pathlib import Path\nr=json.loads(Path('/tmp/environment.log').read_text());src=Path(SOURCE);dst=Path(r['package_path']);assert os.getuid()==1001;assert not dst.exists();dst.mkdir()\nfor row in r['copied_original_input_files']:\n p=src/row['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'];q=dst/row['path'];q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)\nshutil.copy2('/tmp/environment.log',dst/'local_execution_environment.log')\nassert not(dst/'run.json').exists()and not(dst/'run-case').exists()\nos.chdir(dst);os.execv('/bin/bash',['/bin/bash',str(dst/'start.sh')])\n'''.replace('SOURCE',repr(v['package_path']))
 (out/'stage_and_start.py').write_text(script,encoding='utf8')
 name='ch3-local-'+key+'-physical-20261106'
 argv=['docker','create','--name',name,'--label','chapter3.local_campaign=20261106','--label','chapter3.phase=physical',
  '--label','chapter3.case_id='+v['case_id'],'--network','none','--cpus','3','--memory','4g','--memory-swap','4g','--shm-size','1g','--restart','no',
  '--mount',f'type=volume,source={v["volume"]},target={ROOT}',IMAGE,'/usr/bin/python3','/tmp/stage_and_start.py']
 cid=run(argv);receipt.update(container_id=cid,container_name=name,create_argv=argv,state='created_not_started')
 save(out/'physical_container.json',receipt)
 for filename,remote in [('local_execution_environment.log','environment.log'),('stage_and_start.py','stage_and_start.py')]:run(['docker','cp',str(out/filename),cid+':/tmp/'+remote])
 run(['docker','start',cid]);state=json.loads(run(['docker','inspect',cid]))[0]['State']
 receipt.update(state='started_once',started_at_UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),initial_container_state=state)
 save(out/'physical_container.json',receipt);print(json.dumps({'key':key,'container_id':cid,'state':state['Status']}),flush=True)
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--key',required=True);launch(p.parse_args().key)
