"""Observe one exact fresh ERDC handle; collect once, restore CPU quota, never dispatch."""
import argparse,datetime,json,os,subprocess,time
from pathlib import Path
from collect_local_docker_supplements import observe,collect,read,save,call,sha,utc

def restore(cfg,work):
 path=work/'CPU_restore.json'
 if path.exists():return read(path)
 result={'at_UTC':utc(),'reason':'ERDC full-budget exact container terminal; restore previous CPU quotas','containers':[]}
 for old in cfg['quota_restore']:
  obj=json.loads(call(['docker','inspect',old['container_id']]))[0]
  row={'container_id':obj['Id'],'running':obj['State']['Running'],'before_NanoCpus':obj['HostConfig']['NanoCpus']}
  if obj['State']['Running']:
   assert obj['State']['StartedAt']==old['started_at'],'Handle restarted: quota restoration refused'
   call(['docker','update','--cpus','4',obj['Id']])
   after=json.loads(call(['docker','inspect',obj['Id']]))[0]
   assert after['State']['Pid']==obj['State']['Pid'] and after['State']['StartedAt']==obj['State']['StartedAt']
   assert after['HostConfig']['NanoCpus']==4000000000
   row.update(restored=True,after_NanoCpus=after['HostConfig']['NanoCpus'])
  else:row['restored']=False
  result['containers'].append(row)
 save(path,result);return result

def main(config):
 import msvcrt
 cfg=read(config);work=Path(cfg['work_directory']);job=cfg['job']
 assert (work/'cases'/job['key']/'physical_container.json').exists(),'Observation only: no implicit launch'
 lock=(work/'observer.lock').open('a+b');lock.seek(0);lock.write(b'0');lock.flush();lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
 status={'pid':os.getpid(),'started_at_UTC':utc(),'configuration_sha256':sha(config),'running':True,'physical_retry_allowed':False}
 deadline=time.monotonic()+cfg['maximum_hours']*3600
 try:
  while time.monotonic()<deadline:
   try:
    observation,rec=observe(job,work);save(Path(job['latest_observation']),observation)
    save(work/'observations'/job['key']/(str(time.time_ns())+'.json'),observation)
    status.update(last_observation=observation,last_success_at_UTC=utc(),last_error=None)
    if observation['container_state']['Running']:status['state']='native_full_window_attempt_live'
    else:
     status['CPU_restore']=restore(cfg,work)
     if not(observation.get('run_receipt')or{}).get('finished_at'):
      status['state']='terminal_missing_receipt_needs_review';break
     report=collect(job,rec,work)
     if report is False:status['state']='terminal_archive_helper_live'
     else:
      status.update(state='collected_verified_review_ready',task_completion_pass=report['task_completion_pass'],
       per_group_MAPE_percent=report['per_trial_MAPE_percent'],pooled_MAPE_percent=report['pooled_MAPE_percent'],
       model_match_approved=False,Gold_approved=False,review_html=str(Path(job['output'])/'review-output/review.html'));break
   except Exception as error:status.update(last_error=str(error),last_error_at_UTC=utc())
   finally:save(work/'observer_status.json',status)
   time.sleep(cfg['poll_seconds'])
 finally:
  status.update(running=False,exited_at_UTC=utc());save(work/'observer_status.json',status);lock.close()

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);a=p.parse_args();main(a.config.resolve())
