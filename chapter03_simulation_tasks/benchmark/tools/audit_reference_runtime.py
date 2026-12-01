"""Read-only native progress, resource and checkpoint inventory for four named runs."""
import argparse, datetime, hashlib, json, math, os, re, shutil, subprocess, time
from pathlib import Path

CASES={
 'A05-PETN0344-products-v7-hllc':'ch3-a05-0344-products-v7-hllc-launch2-20261106.service',
 'ERDC-SL99-5-0p11kg-v3-products':'ch3-erdc-011-v3-products-20261105.service',
 'Beyer1986-Test4-v2-all-sideon':'ch3-beyer-all-sideon-queued-20261106.service',
 'Denny2022-Corner400g-v1-fullsource-products':'ch3-denny-fullsource-queued-20261106.service',
}
NUMBER=r'[-+\deE.]+'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text())
def cpu_ticks():
 return {line.split()[0]:[int(x)for x in line.split()[1:]]for line in Path('/proc/stat').read_text().splitlines()if re.match(r'^cpu(?:\d+)?\s',line)}
def native_ranks(package):
 rows=[]
 for entry in Path('/proc').iterdir():
  if not entry.name.isdigit():continue
  try:
   if entry.stat().st_uid!=os.getuid():continue
   command=(entry/'cmdline').read_bytes().split(b'\0')
   if not command[0]or Path(command[0].decode()).name!='blastFoam' or(entry/'cwd').resolve()!=package/'run-case':continue
   rows.append({'pid':int(entry.name),'affinity':sorted(os.sched_getaffinity(int(entry.name))),
    'start_identity_ticks':(entry/'stat').read_text().split()[21]})
  except(FileNotFoundError,PermissionError,ProcessLookupError):continue
 return sorted(rows,key=lambda r:r['pid'])
def log_progress(package):
 paths=sorted(package.glob('*-mpirun.log'))
 if not paths:return {}
 log=paths[-1]
 with log.open('rb')as stream:
  stream.seek(max(0,log.stat().st_size-262144));tail=stream.read().decode(errors='replace')
 latest=re.findall(r'^Time = ('+NUMBER+r')',tail,re.M)
 complete=re.findall(r'^Time = ('+NUMBER+r')(.*?)(?:ExecutionTime = ('+NUMBER+r') s\s+ClockTime = ('+NUMBER+r') s)',tail,re.M|re.S)
 complete=[(float(t),float(cpu),float(clock))for t,_,cpu,clock in complete]
 rate=None
 if len(complete)>=2:
  delta=complete[-1][2]-complete[0][2]
  if delta>0:rate=(complete[-1][0]-complete[0][0])/delta
 temperatures=re.findall(r'max\(T\):\s*('+NUMBER+r'), min\(T\):\s*('+NUMBER+r')',tail)
 delta_t=re.findall(r'^deltaT = ('+NUMBER+r')',tail,re.M)
 return {'path':str(log),'bytes':log.stat().st_size,'latest_started_time_s':float(latest[-1])if latest else None,
  'last_completed_logged_time_s':complete[-1][0]if complete else None,
  'recent_complete_log_pairs':len(complete),'recent_rate_simulated_seconds_per_wall_second':rate,
  'recent_rate_observed_wall_interval_s':complete[-1][2]-complete[0][2]if len(complete)>=2 else None,
  'latest_delta_t_s':float(delta_t[-1])if delta_t else None,
  'latest_Tmin_K':float(temperatures[-1][1])if temperatures else None,
  'recent_window_only_not_whole_run_health_verification':True}
def checkpoints(package,ranks):
 records=[];sets=[]
 for index in range(ranks):
  processor=package/'run-case'/f'processor{index}';times={}
  if processor.exists():
   for entry in processor.iterdir():
    if not entry.is_dir():continue
    try:t=float(entry.name)
    except ValueError:continue
    if math.isfinite(t)and t>0:times[t]=entry
  sets.append(set(times));records.append(times)
 common=sorted(set.intersection(*sets))if sets else []
 latest=common[-1]if common else None;files=[]
 if latest is not None:
  for i,values in enumerate(records):
   root=values[latest]
   files.append({'processor':i,'directory':str(root),
    'files':[{'name':p.name,'bytes':p.stat().st_size}for p in sorted(root.iterdir())if p.is_file()]})
 return {'common_positive_time_directories_s':common,'latest_common_time_s':latest,'latest_rank_file_inventory':files,
  'restart_validated':False,'note':'inventory only; live writes may be incomplete. A future continuation requires a verified terminal budget stop, complete checkpoint fields and a new execution/segment record. No restart is dispatched.'}
def inspect(root,case_id,unit):
 package=root/case_id;spec=read(package/'specification.json')
 raw=subprocess.run(['systemctl','show',unit,'-p','ActiveState','-p','MainPID','-p','RuntimeMaxUSec','-p','MemoryCurrent'],capture_output=True,text=True,check=True).stdout
 service=dict(line.split('=',1)for line in raw.splitlines()if '='in line);pid=int(service.get('MainPID','0'))
 receipt=read(package/'run.json')if(package/'run.json').exists()else None
 result={'case_id':case_id,'unit':unit,'service':service,'service_main_exists':pid>0 and Path('/proc',str(pid)).exists(),
  'specification_sha256':sha(package/'specification.json'),'native_ranks':native_ranks(package),
  'physical_receipt_exists':receipt is not None,'complete_required_window_s':spec['comparison']['window_s'],
  'physical_MAPE_computed_by_this_audit':False,'latest_native':log_progress(package)}
 if receipt:
  assert receipt['specification_sha256']==result['specification_sha256']
  result['runtime_budget_s']=spec['runtime']['wall_budget_s']
  result['runtime_elapsed_s']=time.time()-receipt['started_at']
  result['runtime_remaining_s']=receipt['started_at']+spec['runtime']['wall_budget_s']-time.time()
  result['health_failure']=receipt.get('health_failure');result['stop_reason']=receipt.get('stop_reason')
  result['finished_at']=receipt.get('finished_at');result['completed']=receipt.get('completed')
  progress=result['latest_native'];rate=progress.get('recent_rate_simulated_seconds_per_wall_second')
  remaining=max(0,spec['comparison']['window_s'][1]-(progress.get('last_completed_logged_time_s') or 0))
  estimate=remaining/rate if rate and rate>0 else None
  result['linear_remaining_runtime_estimate_s']=estimate
  result['linear_estimate_exceeds_current_budget']=estimate>result['runtime_remaining_s']if estimate is not None else None
  result['estimate_limitations']='Short recent interval, variable CFL and shared-host steal; extrapolation only, not a completion promise.'
  result['checkpoint_inventory']=checkpoints(package,spec['runtime']['mpi_ranks'])
  result['continuation_dispatch_permitted_now']=False
  result['next_action']='Keep observing the verified live original attempt; do not restart from a timeout or a forecast.'if not receipt.get('finished_at')else'Inspect authenticated terminal reason and checkpoint completeness before any separately recorded continuation.'
 else:result['next_action']='Keep observing the existing verified queue; no duplicate dispatch.'
 cg=Path('/sys/fs/cgroup/cpu,cpuacct/system.slice')/unit
 result['cpu_cgroup']={name:(cg/name).read_text()for name in ['cpu.cfs_quota_us','cpu.cfs_period_us','cpu.stat']if(cg/name).exists()}
 return result
def main(root):
 assert os.name=='posix'and os.getuid()==1001
 before=cpu_ticks();time.sleep(3);after=cpu_ticks();cpu={}
 names=['user','nice','system','idle','iowait','irq','softirq','steal','guest','guest_nice']
 for name,values in before.items():
  delta=[y-x for x,y in zip(values,after[name])];total=sum(delta[:8]);cpu[name]={'ticks':dict(zip(names,delta)),'steal_fraction':delta[7]/total if total else None}
 record={'kind':'read_only_runtime_capacity_audit','observed_at_UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
  'code_sha256':sha(Path(__file__)),'uid':os.getuid(),'host_cpu_interval_seconds':3,'host_cpu':cpu,
  'free_disk_bytes':shutil.disk_usage(root).free,'cases':[inspect(root,c,u)for c,u in CASES.items()],
  'solver_dispatched_or_restarted':False,'physical_inputs_modified':False}
 print(json.dumps(record))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args();main(a.root.resolve())
