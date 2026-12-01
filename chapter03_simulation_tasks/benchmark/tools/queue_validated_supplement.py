"""Wait for an actual four-rank slot, then execute one validated case once."""
import argparse,hashlib,json,os,subprocess,time
from pathlib import Path
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):
 t=p.with_suffix('.tmp');t.write_text(json.dumps(d,indent=2)+'\n');t.replace(p)
def active_native_processes(root):
 rows=[]
 for entry in Path('/proc').iterdir():
  if not entry.name.isdigit():continue
  try:
   if entry.stat().st_uid!=os.getuid():continue
   cmd=(entry/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')
   if cmd.startswith('blastFoam ') and (entry/'cwd').resolve().is_relative_to(root):rows.append({'pid':int(entry.name),'command':cmd,'cwd':str((entry/'cwd').resolve())})
  except (PermissionError,FileNotFoundError,ProcessLookupError):continue
 return rows
def inspect(root,parents):
 services={}
 for unit in parents:
  output=subprocess.run(['systemctl','show',unit,'-p','ActiveState','-p','MainPID'],capture_output=True,text=True,check=True).stdout
  props=dict(line.split('=',1)for line in output.splitlines()if '='in line)
  pid=int(props.get('MainPID','0'));props['main_process_exists']=pid>0 and Path('/proc',str(pid)).exists();services[unit]=props
 ranks=active_native_processes(root)
 available=int(next(line.split()[1]for line in Path('/proc/meminfo').read_text().splitlines()if line.startswith('MemAvailable:')))*1024
 active=sum(p.get('ActiveState') in ('active','activating','deactivating','reloading') or p['main_process_exists']for p in services.values())
 return {'observed_at':time.time(),'parent_services':services,'native_ranks':ranks,'available_memory_bytes':available,
  'slot_ready':active<=1 and len(ranks)<=4 and available>=4*1024**3}
def run(package,parent_units=None):
 assert os.getuid()!=0
 queue=package/'queue.json';assert not queue.exists(),'Existing queue attempt refused'
 assert not (package/'run.json').exists() and not (package/'run-case').exists(),'Existing physical attempt refused'
 validation=json.loads((package/'native_validation/receipt.json').read_text())
 assert validation['passed'] and not validation['solver_started'] and validation['finished_at']
 assert validation['specification_sha256']==digest(package/'specification.json')
 parents=parent_units or ['ch3-a05-0344-products-v7-hllc-launch2-20261106.service','ch3-erdc-011-v3-products-20261105.service']
 assert parents and all(unit.startswith('ch3-')and unit.endswith('.service')for unit in parents)
 record={'case_id':package.name,'pid':os.getpid(),'uid':os.getuid(),'started_at':time.time(),'state':'waiting_for_verified_resource_slot',
  'specification_sha256':digest(package/'specification.json'),'queue_code_sha256':digest(Path(__file__)),
  'validation_receipt_sha256':digest(package/'native_validation/receipt.json'),'parents':parents,
  'maximum_wait_s':129600,'solver_restarts_permitted':False,'physical_started_at':None}
 save(queue,record)
 try:
  while time.time()<record['started_at']+record['maximum_wait_s']:
   obs=inspect(package.parent,parents);record['last_slot_observation']=obs;save(queue,record)
   if obs['slot_ready']:
    assert not (package/'run.json').exists() and not (package/'run-case').exists()
    record.update(state='physical_runner_started_once',physical_started_at=time.time());save(queue,record)
    result=subprocess.run(['/bin/bash',str(package/'start.sh')],cwd=package)
    record.update(state='physical_runner_returned',runner_exit_code=result.returncode);return result.returncode
   time.sleep(60)
  record['state']='wait_budget_exhausted_no_physical_dispatch';return 3
 finally:record['queue_finished_at']=time.time();save(queue,record)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);p.add_argument('--parent-unit',action='append');args=p.parse_args();raise SystemExit(run(args.package.resolve(),args.parent_unit))
