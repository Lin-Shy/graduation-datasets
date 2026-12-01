"""One conditional fresh A05 execution after a real healthy budget stop; never a solver retry."""
import argparse,datetime,hashlib,json,math,msvcrt,os,re,subprocess,time
from pathlib import Path
from collect_local_docker_supplements import observe,collect,call,read,save,sha,utc
from collect_supplement_results import verify_archive_files
from launch_local_docker_capacity import capacity_snapshot

def parent_decision(receipt,full_sensors):
 if not receipt.get('finished_at'):return 'not_terminal'
 if receipt.get('health_failure'):return 'health_failure_no_automatic_retry'
 if receipt.get('completed'):
  return 'completed_no_fallback_needed' if full_sensors else 'completed_missing_samples_no_automatic_retry'
 return 'eligible_budget_stop' if receipt.get('stop_reason')=='wall_budget' else 'not_budget_stop_no_automatic_retry'

def parent_proof(cfg):
 root=Path(cfg['parent_evidence']);receipt=root/'run.json'
 if not receipt.exists():return {'decision':'awaiting_authentic_parent_terminal_archive'}
 verify_archive_files(root,cfg['case_id']);run=read(receipt)
 assert run['specification_sha256']==cfg['specification_sha256']
 diagnostics=root/'diagnostics/peak_comparison.json';full=read(diagnostics).get('full_window_all_sensors',False) if diagnostics.exists() else False
 decision=parent_decision(run,full)
 proof={'at_UTC':utc(),'decision':decision,'parent_receipt_sha256':sha(receipt),'parent_manifest_sha256':sha(root/'terminal_archive_manifest.json')}
 if decision!='eligible_budget_stop':return proof
 logs=sorted(root.glob('*-mpirun.log'));assert len(logs)==1
 text=logs[0].read_text(errors='replace')
 bad=re.search(r'FOAM FATAL|\bnan\b|\b[+-]?inf(?:inity)?\b|^\s*(?:\[\d+\]\s*)?Floating point exception(?:\s|$)',text,re.I|re.M)
 temperatures=[float(v) for v in re.findall(r'min\(T\):\s*([-+\deE.]+)',text)]
 times=[float(v) for v in re.findall(r'^Time = ([-+\deE.]+)',text,re.M)]
 if bad or not temperatures or any(not math.isfinite(v) or v<=0 for v in temperatures):
  proof['decision']='native_prefix_health_failure_no_automatic_retry';return proof
 assert times and all(math.isfinite(v) and v>=0 for v in times)
 assert all(command.get('exit_code')==0 for command in run['commands'][:-1])
 proof.update(parent_native_log_sha256=sha(logs[0]),all_logged_Tmin_positive=True,native_time_count=len(times),
  last_started_time_s=max(times),accuracy_values_not_used_for_eligibility=True)
 return proof

def confirm_remote_quiet(cfg):
 p=cfg['remote'];argv=['ssh','-o','Hostname='+p['hostname'],'-o','BatchMode=yes','-o','ConnectTimeout=15',p['ssh_alias'],p['python'],p['root']+'/poll_reference_supplement.py','--package',p['root']+'/'+cfg['case_id'],'--unit',p['unit']]
 record=json.loads(call(argv,90));row=record['receipt']
 assert row['specification_sha256']==cfg['specification_sha256'] and row.get('finished_at') and row.get('stop_reason')=='wall_budget' and not row.get('health_failure')
 assert not record['service_main_process_exists'] and not record['native_processes'] and record['service']['ActiveState'] in ['inactive','failed']
 assert row==read(Path(cfg['parent_evidence'])/'run.json'),'Actual remote terminal receipt differs from preserved parent archive'
 return record

def edge_has_started(cfg):
 path=Path(cfg['edge_physical_record'])
 if not path.exists():return False
 rec=read(path);obj=json.loads(call(['docker','inspect',rec['container_id']]))[0]
 return obj['Id']==rec['container_id'] and not obj['State']['StartedAt'].startswith('0001-') and obj['State']['Status']!='created'

def launch(cfg,proof,work):
 key=cfg['job']['key'];rp=work/'cases'/key/'physical_container.json';assert not rp.exists()
 pre=read(work/'preflight.json');assert pre['passed'] and not pre['physical_integration_started']
 handle=read(work/'preflight_container.json');state=json.loads(call(['docker','inspect',handle['container_id']]))[0]['State']
 assert not state['Running'] and state['ExitCode']==0 and state['Pid']==0
 assert edge_has_started(cfg)
 remote=confirm_remote_quiet(cfg);save(work/'parent_terminal_remote_confirmation.json',remote)
 capacity=capacity_snapshot();assert capacity['can_launch'],'Current native CPU/restoration budget has no slot'
 execution=read(work/'execution_config.json');assert execution['runner_sha256']==sha(work/'run_fullbudget_execution.py')
 target=cfg['package_path'];image=cfg['image_id'];volume=cfg['volume']
 proof.update(remote_confirmation_sha256=sha(work/'parent_terminal_remote_confirmation.json'),preflight_sha256=sha(work/'preflight.json'),capacity_before_launch=capacity)
 save(work/'dispatch_gate_receipt.json',proof)
 code="import hashlib,os;from pathlib import Path;p=Path("+repr(target)+");assert hashlib.sha256((p/'run_fullbudget_execution.py').read_bytes()).hexdigest()=="+repr(execution['runner_sha256'])+";assert hashlib.sha256((p/'execution_config.json').read_bytes()).hexdigest()=="+repr(sha(work/'execution_config.json'))+";os.execv('/usr/bin/python3',['/usr/bin/python3',str(p/'run_fullbudget_execution.py'),'--package',str(p),'--execution',str(p/'execution_config.json')])"
 argv=['docker','create','--name','ch3-local-a05-fullbudget-local1-physical-20261106','--label','chapter3.local_campaign=20261106','--label','chapter3.phase=physical','--label','chapter3.case_id='+cfg['case_id'],'--network','none','--cpus','3','--memory','4g','--memory-swap','4g','--shm-size','1g','--restart','no','--mount',f'type=volume,source={volume},target={cfg["remote"]["root"]}',image,'/usr/bin/python3','-c',code]
 cid=call(argv);rec={'case_id':cfg['case_id'],'key':key,'container_id':cid,'image_id':image,'volume':volume,'package_path':target,'specification_sha256':cfg['specification_sha256'],
  'full_window_s':[0,0.05],'execution_extension':execution,'dispatch_gate_receipt_sha256':sha(work/'dispatch_gate_receipt.json'),'CPU_limit':3,'MPI_ranks':4,'physical_attempt_number':1,'create_argv':argv,'state':'created_not_started','solver_source_or_binary_modified':False}
 save(rp,rec);call(['docker','start',cid]);rec.update(state='started_once',initial_container_state=json.loads(call(['docker','inspect',cid]))[0]['State']);save(rp,rec)

def main(config):
 cfg=read(config);work=Path(cfg['work_directory']);job=cfg['job'];status={'pid':os.getpid(),'started_at_UTC':utc(),'configuration_sha256':sha(config),'running':True,'physical_retry_allowed':False}
 lock=(work/'queue.lock').open('a+b');lock.seek(0);lock.write(b'0');lock.flush();lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
 deadline=time.monotonic()+cfg['maximum_hours']*3600
 try:
  while time.monotonic()<deadline:
   try:
    rp=work/'cases'/job['key']/'physical_container.json'
    if not rp.exists():
     proof=parent_proof(cfg);status.update(state=proof['decision'],last_parent_proof=proof,last_error=None)
     if proof['decision']=='completed_no_fallback_needed':break
     if proof['decision'].endswith('no_automatic_retry'):break
     if proof['decision']=='eligible_budget_stop':
      if not edge_has_started(cfg):status['state']='eligible_budget_stop_awaiting_prior_edge_dispatch'
      else:
       capacity=capacity_snapshot();status['current_capacity']=capacity
       if capacity['can_launch']:launch(cfg,proof,work)
       else:status['state']='eligible_budget_stop_awaiting_CPU_slot'
    if rp.exists():
     observation,rec=observe(job,work);save(Path(job['latest_observation']),observation);save(work/'observations'/job['key']/(str(time.time_ns())+'.json'),observation)
     status.update(last_observation=observation,last_error=None)
     if observation['container_state']['Running']:status['state']='native_full_window_attempt_live'
     elif not(observation.get('run_receipt')or{}).get('finished_at'):status['state']='terminal_missing_receipt_needs_review';break
     else:
      report=collect(job,rec,work)
      if report is False:status['state']='terminal_archive_helper_live'
      else:
       status.update(state='collected_verified_review_ready',task_completion_pass=report['task_completion_pass'],per_group_MAPE_percent=report['per_trial_MAPE_percent'],pooled_MAPE_percent=report['pooled_MAPE_percent'],model_match_approved=False,Gold_approved=False);break
   except Exception as error:status.update(last_error=str(error),last_error_at_UTC=utc())
   finally:status['updated_at_UTC']=utc();save(work/'queue_status.json',status)
   time.sleep(cfg['poll_seconds'])
 finally:
  status.update(running=False,exited_at_UTC=utc());save(work/'queue_status.json',status);lock.close()

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);a=p.parse_args();main(a.config.resolve())
