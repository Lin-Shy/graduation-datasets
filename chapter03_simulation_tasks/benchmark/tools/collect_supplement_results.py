"""Bounded collector for explicitly listed runs; never launches or alters a solver."""
import argparse, datetime, hashlib, json, os, re, shlex, subprocess, sys, tarfile, time
from pathlib import Path

def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while chunk:=f.read(1024*1024):h.update(chunk)
    return h.hexdigest()
def save(p,value):
    p.parent.mkdir(parents=True,exist_ok=True)
    temp=p.with_name(p.name+'.tmp-'+str(os.getpid()))
    temp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8');os.replace(temp,p)

def execute(argv,timeout=120):
    r=subprocess.run(argv,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=timeout)
    if r.returncode:raise RuntimeError(f'Exit {r.returncode}: {argv[0]}: {r.stderr[-2000:]} {r.stdout[-1000:]}')
    return r.stdout

def verify_archive_files(root,case_id):
    root=root.resolve();manifest=read(root/'terminal_archive_manifest.json')
    assert manifest['case_id']==case_id,'Case mismatch'
    assert manifest['terminal_receipt'].get('finished_at'),'Nonterminal manifest'
    for row in manifest['files']:
        p=(root/row['path']).resolve()
        assert p.is_relative_to(root),'Manifest path escape'
        assert p.is_file() and sha(p)==row['sha256'],f'Archive hash mismatch: {row["path"]}'
    assert read(root/'run.json')==manifest['terminal_receipt'],'Terminal receipt mismatch'
    return manifest

def ingest_archive(archive,destination,case_id):
    """Extract only regular files/directories, then verify every archived evidence hash."""
    destination=destination.resolve()
    if destination.exists():return verify_archive_files(destination,case_id)
    staging=destination.with_name(destination.name+'.staging-'+str(os.getpid())+'-'+str(time.time_ns()))
    staging.mkdir(parents=True)
    with tarfile.open(archive,'r:gz') as tar:
        members=tar.getmembers();assert len(members)<100000,'Unexpected archive member count'
        total=0
        for m in members:
            target=(staging/m.name).resolve()
            assert target.is_relative_to(staging) and not Path(m.name).is_absolute(),'Archive path escape'
            assert m.isfile() or m.isdir(),'Links/devices refused'
            total+=m.size;assert total<8*1024**3,'Archive size limit exceeded'
        for m in members:
            target=staging/m.name
            if m.isdir():target.mkdir(parents=True,exist_ok=True)
            else:
                target.parent.mkdir(parents=True,exist_ok=True)
                with tar.extractfile(m) as src,target.open('xb') as dst:
                    while chunk:=src.read(1024*1024):dst.write(chunk)
    manifest=verify_archive_files(staging,case_id);staging.rename(destination)
    return manifest

def remote(config,command,timeout=120):
    return execute(['ssh','-o','Hostname='+config['hostname'],'-o','BatchMode=yes','-o','ConnectTimeout=15',
                    '-o','ServerAliveInterval=20','-o','ServerAliveCountMax=2',config['ssh_alias'],command],timeout)

def terminal_quiet(observation):
    return (observation['service'].get('ActiveState') in ('inactive','failed')
        and not observation.get('service_main_process_exists') and not observation.get('native_processes'))

def collect(config,job,state):
    case_id=job['case_id'];root=config['remote_root'];package=root+'/'+case_id
    py=config['remote_python'];archive=package+'-terminal.tar.gz'
    command=(f'if [ ! -f {shlex.quote(archive)} ]; then '
             f'{shlex.quote(py)} {shlex.quote(root+"/archive_supplement_attempt.py")} --package {shlex.quote(package)}; fi')
    remote(config,command,600)
    code='import hashlib,json,pathlib;p=pathlib.Path('+repr(archive)+');h=hashlib.sha256();f=p.open("rb");[h.update(chunk) for chunk in iter(lambda:f.read(1024*1024),b"")];f.close();print(json.dumps({"sha256":h.hexdigest(),"bytes":p.stat().st_size}))'
    metadata=json.loads(remote(config,shlex.quote(py)+' -c '+shlex.quote(code),600))
    output=Path(job['output']);output.mkdir(parents=True,exist_ok=True)
    local=output/(case_id+'-terminal.tar.gz')
    if not local.exists():
        temporary=local.with_suffix('.download-'+str(os.getpid()))
        execute(['scp','-o','Hostname='+config['hostname'],'-o','BatchMode=yes','-o','ConnectTimeout=15',
                 config['ssh_alias']+':'+archive,str(temporary)],1800)
        assert sha(temporary)==metadata['sha256'],'Downloaded archive hash mismatch';temporary.rename(local)
    assert sha(local)==metadata['sha256'],'Existing local archive differs from remote'
    save(output/'collection_receipt.json',{'collected_at_UTC':utc(),'case_id':case_id,'archive':metadata,
         'remote_archive':archive,'collector_only_no_solver_mutations':True})
    evidence=output/'evidence';ingest_archive(local,evidence,case_id)
    review=output/'review-output'
    if review.exists():
        # A failed render may have left a partial directory; preserve it and render separately.
        manifest=review/'output_manifest.json'
        if not manifest.exists():review=output/('review-output-retry-'+str(time.time_ns()))
        else:
            for row in read(manifest)['files']:assert sha(review/row['path'])==row['sha256']
            report=read(review/'review.json')
            assert report['terminal_manifest_sha256']==sha(evidence/'terminal_archive_manifest.json')
            assert report['input_specification_sha256']==sha(Path(job['inputs'])/'specification.json')
    if not review.exists():
        execute([sys.executable,str(Path(__file__).with_name('render_supplement_review.py')),
            '--inputs',job['inputs'],'--evidence',str(evidence),'--output',str(review)],1800)
    report=read(review/'review.json')
    state.update(state='collected_verified_review_ready',review_html=str(review/'review.html'),
                 peak_MAPE_percent=report['pooled_MAPE_percent'],task_completion_pass=report['task_completion_pass'],
                 model_match_approved=False,Gold_approved=False,collected_at_UTC=utc())

def run(config_path,once=False):
    config=read(config_path);work=Path(config['work_directory']);work.mkdir(parents=True,exist_ok=True)
    assert re.fullmatch(r'[A-Za-z0-9_.-]+',config['hostname'])
    assert re.fullmatch(r'[A-Za-z0-9_-]+',config['ssh_alias'])
    assert re.fullmatch(r'/[A-Za-z0-9_./-]+',config['remote_root'])
    assert re.fullmatch(r'/[A-Za-z0-9_./-]+',config['remote_python'])
    for job in config['jobs']:
        assert re.fullmatch(r'[A-Za-z0-9_.-]+',job['case_id'])
        assert re.fullmatch(r'[A-Za-z0-9_.-]+\.service',job['unit'])
        assert read(Path(job['inputs'])/'specification.json')['case_id']==job['case_id']
    # OS-held lock is released on process exit; an old filename alone is never liveness evidence.
    import msvcrt
    lock=(work/'collector.lock').open('a+b');lock.seek(0);lock.write(b'0');lock.flush();lock.seek(0)
    msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    status_path=work/'collector_status.json'
    status=read(status_path) if status_path.exists() else {'jobs':{}}
    status.update(pid=os.getpid(),started_at_UTC=utc(),collector_running=True,collector_configuration_sha256=sha(config_path),
        scope='observe listed runs, collect terminal evidence and render fixed comparisons; no dispatch/restart/solver changes',
        deadline_epoch=time.time()+config['maximum_hours']*3600)
    save(status_path,status)
    try:
        while time.time()<status['deadline_epoch']:
            for job in config['jobs']:
                state=status['jobs'].setdefault(job['case_id'],{})
                if state.get('state')=='collected_verified_review_ready':continue
                try:
                    root=config['remote_root'];package=root+'/'+job['case_id']
                    cmd=' '.join(shlex.quote(s) for s in [config['remote_python'],root+'/poll_reference_supplement.py',
                                                       '--package',package,'--unit',job['unit']])
                    observation=json.loads(remote(config,cmd));state['last_observation']=observation
                    state['last_success_at_UTC']=utc();state['last_error']=None
                    stamp=observation['observed_at_UTC'].replace(':','').replace('.','')
                    save(work/'observations'/job['case_id']/(stamp+'.json'),observation)
                    save(Path(job['latest_observation']),observation)
                    receipt=observation.get('receipt') or {}
                    if terminal_quiet(observation):
                        if receipt.get('finished_at'):collect(config,job,state)
                        else:state['state']='terminal_without_final_receipt_needs_review'
                    elif receipt.get('finished_at'):state['state']='waiting_for_service_and_scorer_exit'
                    elif not receipt and not observation.get('native_processes'):
                        state['state']='service_live_without_physical_receipt_yet' if observation.get('verified_live') else 'observed_unconfirmed_waiting'
                    else:state['state']='observed_running' if observation.get('verified_live') else 'observed_unconfirmed_waiting'
                except Exception as exc:
                    state.update(last_error=str(exc),last_error_at_UTC=utc())
                    state.setdefault('state','observation_or_collection_error_retrying')
                status['updated_at_UTC']=utc();save(status_path,status)
            if all(s.get('state') in ('collected_verified_review_ready','terminal_without_final_receipt_needs_review')
                   for s in status['jobs'].values()):break
            if once:break
            time.sleep(config['poll_seconds'])
    finally:
        status.update(collector_exited_at_UTC=utc(),collector_running=False)
        save(status_path,status);lock.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);p.add_argument('--once',action='store_true')
    a=p.parse_args();run(a.config.resolve(),a.once)
