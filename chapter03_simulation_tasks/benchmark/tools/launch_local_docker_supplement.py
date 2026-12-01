"""One fixed physical attempt after local native validation and queue migration."""
import argparse,datetime,hashlib,json,shutil,subprocess
from pathlib import Path
B=Path(__file__).resolve().parents[1]
P=B/'supplementary_simulations/20261105'
E=P/'runtime_execution/local_docker_20261106'


def run(argv):
 p=subprocess.run(argv,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=120)
 assert p.returncode==0,(argv,p.stderr,p.stdout)
 return p.stdout.strip()


def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf8')


def launch(key):
 assert key in ['beyer','denny','a04-flat','a04-edge']
 out=E/'cases'/key;validation=read(out/'validation_container.json')
 assert validation['state']=='native_validation_passed_no_physical_solver'
 migration=read(out/'remote_queue_migration.json')
 assert not migration['original_physical_attempt_started'] and not migration['run_receipt_or_case_existed']
 assert migration['specification_sha256']==validation['specification_sha256']
 assert migration['local_validation_receipt_sha256']==validation['validation_receipt_sha256']
 assert migration['after_service']['ActiveState']in['inactive','failed'] and not migration['native_processes_after']
 assert not(out/'physical_container.json').exists(),'Existing physical dispatch record refused'
 compat=read(E/'compatibility_v3.json');assert compat['passed']and compat['stderr_empty']
 assert compat['image_id']==validation['image_id']==migration['local_image_id']
 state=json.loads(run(['docker','inspect',validation['container_id']]))[0]
 assert not state['State']['Running']and state['State']['ExitCode']==0 and state['State']['Pid']==0
 active=run(['docker','ps','--filter','label=chapter3.local_campaign=20261106','--format','{{.ID}}']).splitlines()
 assert len(active)<3,'Three native slots occupied; defer, never duplicate'
 assert shutil.disk_usage('C:/').free>8*1024**3
 case_id=validation['case_id'];package=validation['package_path'];spec=read(P/case_id/'specification.json')
 assert sha(P/case_id/'specification.json')==validation['specification_sha256']
 name='ch3-local-'+key+'-physical-20261106'
 shell=(f'test ! -e "{package}/run.json" && test ! -e "{package}/run-case" && '
        f'cp /tmp/local_execution_environment.log "{package}/local_execution_environment.log" && '
        f'exec /bin/bash "{package}/start.sh"')
 argv=['docker','create','--name',name,'--label','chapter3.local_campaign=20261106',
       '--label','chapter3.phase=physical','--label','chapter3.case_id='+case_id,
       '--network','none','--cpus','4','--memory','4g','--memory-swap','4g','--shm-size','1g',
       '--restart','no','--mount',f'type=volume,source={validation["volume"]},target=/data/chapter3-agent-development/supplement-20261105',
       validation['image_id'],'/bin/bash','-c',shell]
 cid=run(argv)
 receipt={'kind':'physical_attempt_on_new_execution_platform_same_frozen_case',
          'case_id':case_id,'key':key,'container_id':cid,'container_name':name,
          'image_id':validation['image_id'],'volume':validation['volume'],'package_path':package,
          'created_at_UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
          'create_argv':argv,'specification_sha256':validation['specification_sha256'],
          'native_validation_receipt_sha256':validation['validation_receipt_sha256'],
          'remote_queue_migration_sha256':sha(out/'remote_queue_migration.json'),
          'runtime_compatibility_sha256':sha(E/'compatibility_v3.json'),
          'native_runtime_export_sha256':read(E/'native-runtime-20261106-receipt.json')['archive_sha256'],
          'host_OS':'Windows DockerDesktop WSL2; Ubuntu22.04 container glibc2.35',
          'original_runtime_OS':'CentOS8; original native program and library bytes copied unchanged',
          'execution_is_bitwise_identical_to_remote_claimed':False,
          'fixed_case_physics_changed':False,'solver_source_or_binary_modified':False,
          'mpi_ranks':4,'CPU_limit':4,'memory_limit_GiB':4,'full_window_s':spec['comparison']['window_s'],
          'MPI_transport':'self,vader,tcp;ob1;single container','restart_policy':'no',
          'model_match_approved':False,'Gold_approved':False,'human_admission_changed':False,
          'state':'container_created_not_started'}
 save(out/'physical_container.json',receipt)
 save(out/'local_execution_environment.log',receipt)
 run(['docker','cp',str(out/'local_execution_environment.log'),cid+':/tmp/local_execution_environment.log'])
 run(['docker','start',cid]);observed=json.loads(run(['docker','inspect',cid]))[0]
 assert observed['State']['Running']and observed['State']['Pid']>0
 receipt.update(state='physical_runner_started_once',started_at_UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),daemon_host_PID=observed['State']['Pid'])
 save(out/'physical_container.json',receipt)
 print(json.dumps({'case_id':case_id,'container_id':cid,'state':receipt['state'],'full_window_s':receipt['full_window_s']}),flush=True)


if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--key',action='append',required=True);a=p.parse_args()
 for key in a.key:launch(key)
