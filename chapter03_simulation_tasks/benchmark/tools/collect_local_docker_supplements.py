"""Observe real containers, dispatch a validated pending slot, collect terminal evidence.

Never retries a physical attempt or admits a benchmark case. Docker handles and
the original fixed scorer are authoritative; polling failures do not restart jobs.
"""
import argparse,datetime,hashlib,json,os,subprocess,sys,time
from pathlib import Path
from collect_supplement_results import ingest_archive
from launch_local_docker_supplement import launch as launch_original
from launch_local_docker_v4 import launch as launch_v4


def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):
 p.parent.mkdir(parents=True,exist_ok=True)
 tmp=p.with_name(p.name+'.tmp-'+str(os.getpid()))
 tmp.write_text(json.dumps(d,indent=2)+'\n',encoding='utf8');tmp.replace(p)
def call(argv,timeout=120):
 p=subprocess.run(argv,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=timeout)
 if p.returncode:raise RuntimeError(str(argv[:3])+': '+p.stderr[-2000:]+p.stdout[-1000:])
 return p.stdout.strip()


def observe(job,work):
 rec=read(work/'cases'/job['key']/'physical_container.json')
 container=json.loads(call(['docker','inspect',rec['container_id']]))[0]
 assert container['Id']==rec['container_id']
 state=container['State'];result={'observed_at_UTC':utc(),'case_id':rec['case_id'],
  'container_id':rec['container_id'],'container_state':state,
  'image_reference':container['Config']['Image'],'physical_window_s':rec['full_window_s'],
  'physical_MAPE_available_from_this_observation':False}
 if state['Running']:
  code=('import json,re;from pathlib import Path;p=Path('+repr(rec['package_path'])+');'
        'f=p/"run.json";r=json.loads(f.read_text()) if f.exists() else None;'
        'logs=sorted(p.glob("*-mpirun.log"));t="";'
        '\nif logs:\n with logs[-1].open("rb") as h:\n  h.seek(max(0,logs[-1].stat().st_size-65536));t=h.read().decode(errors="replace")\n'
        'times=re.findall(r"^Time = ([-+\deE.]+)",t,re.M);'
        'print(json.dumps({"run_receipt":r,"latest_started_time_s":float(times[-1]) if times else None}))')
  result.update(json.loads(call(['docker','exec',rec['container_id'],'/usr/bin/python3','-c',code],60)))
  result['native_process_table']=call(['docker','top',rec['container_id'],'-eo','pid,comm,args'],30)
 else:
  assert state['Pid']==0
  target=work/'cases'/job['key']/'latest_terminal_run_receipt.json'
  call(['docker','cp',rec['container_id']+':'+rec['package_path']+'/run.json',str(target)],60)
  result['run_receipt']=read(target)
 return result,rec


def collect(job,rec,work):
 local=work/'cases'/job['key'];out=Path(job['output']);out.mkdir(parents=True,exist_ok=True)
 helper_record=local/'archive_container.json'
 if helper_record.exists():
  helper=read(helper_record);cid=helper['container_id']
 else:
  script=Path(__file__).with_name('archive_supplement_attempt.py')
  argv=['docker','create','--name','ch3-local-'+job['key']+'-archive-20261106','--network','none',
   '--cpus','1','--memory','1g','--mount',f'type=volume,source={rec["volume"]},target=/data/chapter3-agent-development/supplement-20261105',
   rec['image_id'],'/usr/bin/python3','/tmp/archive_supplement_attempt.py','--package',rec['package_path']]
  cid=call(argv);helper={'container_id':cid,'argv':argv,'archive_helper_sha256':sha(script),'state':'created'}
  save(helper_record,helper)
  call(['docker','cp',str(script),cid+':/tmp/archive_supplement_attempt.py'])
  call(['docker','start',cid]);helper['state']='started_once';save(helper_record,helper)
 # A live archive helper is another actual handle; resume observing it, never rerun.
 state=json.loads(call(['docker','inspect',cid]))[0]['State']
 if state['Running']:return False
 assert state['Status']=='exited' and state['ExitCode']==0 and state['Pid']==0
 metadata=json.loads(call(['docker','logs',cid]));archive=out/(rec['case_id']+'-terminal.tar.gz')
 if not archive.exists():call(['docker','cp',cid+':'+metadata['path'],str(archive)],600)
 assert sha(archive)==metadata['sha256']
 save(out/'collection_receipt.json',{'collected_at_UTC':utc(),'case_id':rec['case_id'],'archive':metadata,
  'physical_container_id':rec['container_id'],'archive_container_id':cid,'execution_image_id':rec['image_id'],
  'original_frozen_specification_sha256':rec['specification_sha256'],'no_physical_restart':True})
 evidence=out/'evidence';ingest_archive(archive,evidence,rec['case_id'])
 review=out/'review-output'
 if not review.exists():
  call([sys.executable,str(Path(__file__).with_name('render_supplement_review.py')),
        '--inputs',job['inputs'],'--evidence',str(evidence),'--output',str(review)],1800)
 else:
  for row in read(review/'output_manifest.json')['files']:assert sha(review/row['path'])==row['sha256']
 return read(review/'review.json')


def main(config_path,once=False):
 import msvcrt
 cfg=read(config_path);work=Path(cfg['work_directory']);status_path=work/cfg.get('status_filename','controller_status.json')
 lock=(work/cfg.get('lock_filename','controller.lock')).open('a+b');lock.seek(0);lock.write(b'0');lock.flush();lock.seek(0)
 msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
 status=read(status_path) if status_path.exists() else {'jobs':{}}
 status.update(pid=os.getpid(),started_at_UTC=utc(),running=True,configuration_sha256=sha(config_path),
  scope='observe existing local native handles; dispatch only previously validated pending cases; no physical retries, source repair or admission')
 deadline=time.time()+cfg['maximum_hours']*3600
 try:
  while time.time()<deadline:
   for job in cfg['jobs']:
    key=job['key'];item=status['jobs'].setdefault(key,{})
    if item.get('state')in['collected_verified_review_ready','terminal_missing_final_receipt_needs_review']:continue
    try:
     rp=work/'cases'/key/'physical_container.json'
     if not rp.exists():
      active=call(['docker','ps','--filter','label=chapter3.local_campaign=20261106','--format','{{.ID}}']).splitlines()
      if len(active)<3:
       (launch_v4 if '-local' in key else launch_original)(key)
      else:
       item.update(state='validated_pending_actual_native_slot',active_container_ids=active,last_checked_at_UTC=utc());continue
     observation,rec=observe(job,work)
     save(Path(job['latest_observation']),observation)
     save(work/'observations'/key/(str(time.time_ns())+'.json'),observation)
     item.update(last_observation=observation,last_success_at_UTC=utc(),last_error=None)
     if observation['container_state']['Running']:
      item['state']='native_attempt_live'
     elif not(observation.get('run_receipt')or{}).get('finished_at'):
      item['state']='terminal_missing_final_receipt_needs_review'
     else:
      report=collect(job,rec,work)
      if report is False:item['state']='terminal_archive_helper_live'
      else:
       item.update(state='collected_verified_review_ready',task_completion_pass=report['task_completion_pass'],
        per_group_MAPE_percent=report['per_trial_MAPE_percent'],pooled_MAPE_percent=report['pooled_MAPE_percent'],
        model_match_approved=False,Gold_approved=False,review_html=str(Path(job['output'])/'review-output/review.html'))
    except Exception as err:
     item.update(last_error=str(err),last_error_at_UTC=utc());item.setdefault('state','observation_or_collection_error_retry_same_handle')
    finally:
     status['updated_at_UTC']=utc();save(status_path,status)
   if all(v.get('state')in['collected_verified_review_ready','terminal_missing_final_receipt_needs_review']for v in status['jobs'].values()) and len(status['jobs'])==len(cfg['jobs']):break
   if once:break
   time.sleep(cfg['poll_seconds'])
 finally:
  status.update(running=False,controller_exited_at_UTC=utc());save(status_path,status);lock.close()


if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);p.add_argument('--once',action='store_true');a=p.parse_args();main(a.config.resolve(),a.once)
