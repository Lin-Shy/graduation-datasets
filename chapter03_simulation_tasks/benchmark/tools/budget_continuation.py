"""Separate, auditable preparation/validation/execution of a healthy budget restart.

No live attempt is stopped. No numerical/material/geometry input is repaired.
Validation and execution require their predeclared ordinary-user systemd units.
"""
import argparse, datetime, hashlib, importlib.util, json, math, os, re, shlex, shutil, signal, subprocess, sys, time
try:import fcntl
except ImportError:fcntl=None
from pathlib import Path
import score_native_continuation_chain as chain

class GuardError(RuntimeError):pass
class PhysicalStateError(GuardError):pass
def require(value,message):
 if not value:raise GuardError(message)
def read(path):return json.loads(path.read_text())
def sha(path):return chain.sha(path)
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def save(path,data):
 path.parent.mkdir(parents=True,exist_ok=True);temp=path.with_suffix('.tmp');temp.write_text(json.dumps(data,indent=2)+'\n');temp.replace(path)
def props(unit):
 require(re.fullmatch(r'ch3-[a-zA-Z0-9_.-]+\.service',unit),'invalid chapter3 unit')
 result=subprocess.run(['systemctl','show',unit,'-p','ActiveState','-p','MainPID','-p','LoadState'],capture_output=True,text=True,check=True)
 return dict(line.split('=',1)for line in result.stdout.splitlines()if '='in line)
def active(properties):
 pid=int(properties.get('MainPID','0'))
 return properties.get('ActiveState')in('active','activating','deactivating','reloading')or(pid>0 and Path('/proc',str(pid)).exists())
def native_processes(root,include_launcher=False):
 found=[]
 for entry in Path('/proc').iterdir():
  if not entry.name.isdigit():continue
  try:
   if entry.stat().st_uid!=os.getuid():continue
   args=(entry/'cmdline').read_bytes().split(b'\0');name=Path(args[0].decode()).name if args[0]else''
   if name not in({'blastFoam','mpirun','orterun'}if include_launcher else{'blastFoam'}):continue
   cwd=(entry/'cwd').resolve()
   if cwd.is_relative_to(root):found.append({'pid':int(entry.name),'command':name,'cwd':str(cwd)})
  except(FileNotFoundError,PermissionError,ProcessLookupError):continue
 return found
def parent_terminal(parent,unit):
 state=props(unit)
 require(not active(state),'parent service still live; no continuation or replacement')
 receipt=read(parent/'run.json')
 require(not receipt.get('synthetic_fixture_only'),'synthetic artifacts cannot authorize native continuation')
 process=Path('/proc',str(receipt['pid']))
 if process.exists():
  command=(process/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')
  matching=(str(parent)in command or(process/'cwd').resolve()==parent)and('run_reference_supplement.py'in command or'budget_continuation.py'in command)
  require(not matching,'original runner process still exists')
 require(not native_processes(parent,include_launcher=True),'original MPI/solver processes still exist')
 require(receipt.get('finished_at')and receipt.get('stop_reason')=='wall_budget'and not receipt.get('completed')and receipt.get('health_failure')is None,'parent is not a healthy terminal budget stop')
 if(parent/'execution_segment.json').exists():require(receipt.get('execution_segment_sha256')==sha(parent/'execution_segment.json'),'parent continuation record changed')
 actual,times=chain.terminal_archive(parent)
 require(actual==receipt,'terminal archive receipt changed')
 require((parent.parent/(parent.name+'-terminal.tar.gz')).is_file(),'original terminal archive not yet created')
 return receipt,times
def frozen_inputs(parent):
 spec=read(parent/'specification.json')
 for group,root in [('input_files',parent/'case'),('package_code',parent),('source_files',parent)]:
  for row in spec[group]:
   file=(root/row['path']).resolve()
   require(file.is_relative_to(root.resolve())and sha(file)==row['sha256'],'frozen condition/code/source changed: '+row['path'])
 require(spec['runtime']['mpi_ranks']==4,'this continuation implementation requires four native ranks')
 return spec
def field_reader(parent):
 file=parent/'foam_fields_snapshot.py'
 expected=next((r['sha256']for r in read(parent/'specification.json')['package_code']if r['path']==file.name),None)
 if not expected:
  file=Path(__file__).with_name('continuation_foam_fields_snapshot.py');expected='36eb0dde71a5948b21d41c94588f8206c9f50ad3d5ed2f41bda3768f4b737a5d'
 require(sha(file)==expected,'missing/changed explicitly frozen binary-field reader')
 loader=importlib.util.spec_from_file_location('continuation_frozen_fields',file);module=importlib.util.module_from_spec(loader);loader.loader.exec_module(module)
 frozen_layout=None
 def read_frozen(path):
  nonlocal frozen_layout
  with path.open('rb')as stream:header=stream.read(4096).split(b'internalField',1)[0]
  if re.search(rb'\bformat\s+binary\s*;',header)and not re.search(rb'\barch\s+"',header):
   if frozen_layout is None:frozen_layout=operator_binary_layout()
   return module.read_field(path,binary_layout=frozen_layout)
  return module.read_field(path)
 read_frozen.reader_source_path=str(file);read_frozen.reader_code_sha256=expected
 return read_frozen
def operator_binary_layout():
 record=read(Path(__file__).with_name('native_binary_layout.json'))
 require(record['kind']=='operator_frozen_native_binary_layout_from_verified_installed_build','missing verified operator binary layout')
 require(record['environment']['WM_OPTIONS']=='linux64GccDPInt32Opt'and record['environment']['WM_LABEL_SIZE']=='32'and record['environment']['WM_PRECISION_OPTION']=='DP','unverified native scalar/label build')
 require(record['binary_layout']=={'byte_order':'little','label_bits':32,'scalar_bits':64},'binary layout contradicts recorded build')
 for native in record['native_executables']:
  path=Path(native['path']);require(path.is_file()and sha(path)==native['sha256'],'native binary ABI changed after operator freeze')
  with path.open('rb')as stream:header=stream.read(16)
  require(header[:4]==b'\x7fELF'and header[4]==2 and header[5]==1,'native executable architecture contradicts frozen layout')
 return record['binary_layout']
def source_phase(case,spec):
 text=(case/'constant/phaseProperties').read_text()
 matches=re.findall(r'\bphases\s*\(([^)]+)\)\s*;',text)
 require(len(matches)==1,'unresolved native phase list')
 names=matches[0].split();other=[x for x in names if x!='air']
 require(len(names)==2 and len(other)==1 and 'air'in names,'two-phase source/air condition required')
 require(spec.get('source_phase')is None or spec['source_phase']==other[0],'source phase contradicts frozen native dictionary')
 return other[0]
def inspect_checkpoint(case,spec,checkpoint,read_field):
 source=source_phase(case,spec);needed=['p','U','T','e','alpha.'+source,'rho.'+source,'rho.air'];ranks=[]
 for i in range(4):
  processor=case/f'processor{i}'
  matches=[p for p in processor.iterdir()if p.is_dir()and re.fullmatch(r'[-+\deE.]+',p.name)and float(p.name)==checkpoint]
  require(len(matches)==1,'missing/ambiguous rank checkpoint directory')
  directory=matches[0];values={};files=[]
  clock=directory/'uniform/time';require(clock.is_file(),'missing native checkpoint clock')
  clock_text=re.sub(r'/\*.*?\*/|//[^\n]*','',clock.read_text(),flags=re.S)
  clock_value=re.search(r'\bvalue\s+([-+\deE.]+)\s*;',clock_text)
  delta=re.search(r'\bdeltaT\s+([-+\deE.]+)\s*;',clock_text)
  require(clock_value and abs(float(clock_value[1])-checkpoint)<=1e-10 and delta and math.isfinite(float(delta[1]))and float(delta[1])>0,'invalid native checkpoint clock')
  for name in needed:
   file=directory/name;require(file.is_file(),'missing checkpoint field '+str(file))
   try:field=read_field(file)
   except ValueError as error:
    if str(error)=='nonfinite_field':raise PhysicalStateError('nonfinite checkpoint state; no automatic continuation')from error
    raise
   minimum=min(field['internal']);maximum=max(field['internal'])
   if name=='T'and minimum<=0:raise PhysicalStateError('nonpositive checkpoint temperature; no automatic continuation')
   if name in('p','rho.'+source,'rho.air')and minimum<=0:raise PhysicalStateError('nonpositive checkpoint pressure/density; no automatic continuation')
   if name.startswith('alpha.')and(minimum< -1e-10 or maximum>1+1e-10):raise PhysicalStateError('out-of-bounds checkpoint volume fraction; no automatic continuation')
   values[name]={'minimum':minimum,'maximum':maximum,'internal_count':field['count']}
  for file in sorted(directory.rglob('*')):
   if file.is_file():
    require(file.resolve().is_relative_to(case.resolve()),'external checkpoint link refused')
    files.append({'path':file.relative_to(case).as_posix(),'sha256':sha(file),'bytes':file.stat().st_size})
  ranks.append({'processor':i,'directory':directory.name,'fields':values,'files':files})
 return ranks
def assess(parent,unit):
 receipt,times=parent_terminal(parent,unit);spec=frozen_inputs(parent)
 require(receipt['specification_sha256']==sha(parent/'specification.json'),'parent specification mismatch')
 reader=field_reader(parent);sets=[]
 for i in range(4):
  processor=parent/'run-case'/f'processor{i}';require(processor.is_dir(),'missing processor checkpoint data')
  candidates=set()
  for p in processor.iterdir():
   try:value=float(p.name)
   except ValueError:continue
   if p.is_dir()and math.isfinite(value)and receipt.get('segment_start_time_s',0)+1e-10<value<spec['comparison']['window_s'][1]and value<=times[-1]+1e-10:candidates.add(value)
  sets.append(candidates)
 eligible=[];rejected=[];snapshots={}
 for checkpoint in sorted(set.intersection(*sets)):
  try:snapshots[checkpoint]=inspect_checkpoint(parent/'run-case',spec,checkpoint,reader);eligible.append(checkpoint)
  except PhysicalStateError:raise
  except(ValueError,GuardError,OSError)as error:rejected.append({'time_s':checkpoint,'reason':str(error)})
 require(eligible,'no positive complete common checkpoint; do not restart from zero')
 chosen=max(eligible)
 # Every required native sensor must actually reach the checkpoint.
 for sensor in spec['comparison']['required_sensors']:
  values,_=chain.samples(parent,sensor);chain.closest_time(values,chosen)
 return {'eligible':True,'observed_at_UTC':utc(),'parent':str(parent),'parent_unit':unit,
  'parent_receipt_sha256':sha(parent/'run.json'),'parent_terminal_manifest_sha256':sha(parent/'terminal_archive_manifest.json'),
  'condition_specification_sha256':sha(parent/'specification.json'),'eligible_complete_common_checkpoints_s':eligible,
  'rejected_incomplete_checkpoints':rejected,'checkpoint_time_s':chosen,'rank_fields':snapshots[chosen]}
def safe_copytree(source,target,root):
 for file in source.rglob('*'):
  if file.is_file():require(file.resolve().is_relative_to(root),'external source link refused')
 shutil.copytree(source,target)
def prepare(parent,unit,output,validation_unit,execution_unit,wall_seconds):
 assessment=assess(parent,unit);spec=read(parent/'specification.json')
 require(output.parent==parent.parent and not output.exists(),'new sibling package required; existing attempts are never overwritten')
 require(86400<=wall_seconds<=7*86400,'continuation execution budget must be1–7days')
 props(validation_unit);props(execution_unit);require(validation_unit!=execution_unit and not active(props(validation_unit))and not active(props(execution_unit)),'new distinct inactive units required')
 source_case=parent/'run-case';selected=assessment['checkpoint_time_s']
 estimated=sum(p.stat().st_size for p in source_case.rglob('*')if p.is_file())
 require(shutil.disk_usage(output.parent).free>estimated+6*1024**3,'insufficient disk reserve for a separate checkpoint copy')
 output.mkdir()
 save(output/'continuation_preparation.json',{'kind':'incomplete_preparation_record','started_at_UTC':utc(),'assessment':assessment})
 safe_copytree(parent/'case',output/'case',parent.resolve())
 for key in ['package_code','source_files']:
  for row in spec[key]:
   file=parent/row['path'];target=output/row['path'];target.parent.mkdir(parents=True,exist_ok=True)
   if not target.exists():shutil.copy2(file,target)
 shutil.copy2(parent/'specification.json',output/'specification.json')
 if(parent/'source_initialization.json').exists():shutil.copy2(parent/'source_initialization.json',output/'source_initialization.json')
 case=output/'run-case';case.mkdir()
 for name in ['constant','system','0']:safe_copytree(source_case/name,case/name,parent.resolve())
 for rank in assessment['rank_fields']:
  destination=case/f"processor{rank['processor']}";destination.mkdir()
  for name in ['constant',rank['directory']]:safe_copytree(source_case/f"processor{rank['processor']}"/name,destination/name,parent.resolve())
 control=case/'system/controlDict';before=(parent/'case/system/controlDict').read_text();after,count=re.subn(r'\bstartFrom\s+startTime\s*;','startFrom latestTime;',before)
 require(count==1,'unexpected controlDict; only original startFrom may change')
 control.write_text(after)
 copied=inspect_checkpoint(case,spec,selected,field_reader(parent));require(copied==assessment['rank_fields'],'checkpoint copy differs')
 plan={'kind':'separate_budget_continuation_preparation','prepared_at_UTC':utc(),'assessment':assessment,
  'synthetic_fixture_only':bool(assessment.get('synthetic_fixture_only')),
  'validation_unit':validation_unit,'execution_unit':execution_unit,'wall_budget_s':wall_seconds,
  'mpi_ranks':4,'memory_limit_GiB':4,'CPU_quota_percent':400,'minimum_free_disk_GiB':6,
  'control_original_sha256':sha(parent/'case/system/controlDict'),'control_executed_sha256':sha(control),
  'only_control_change':'startFrom startTime -> latestTime','frozen_condition_unchanged':True,
  'source_initialization_note':'retained original t=0 source audit, not a new source injection at checkpoint',
  'builder_code_sha256':sha(Path(__file__)),'chain_verifier_code_sha256':sha(Path(chain.__file__)),
  'binary_field_reader_sha256':field_reader(parent).reader_code_sha256,
  'native_binary_layout_record_sha256':sha(Path(__file__).with_name('native_binary_layout.json')),
  'native_checkpoint_validated':False,'solver_started':False}
 starts={}
 for name,phase,unit,limit in [('start_validation.sh','validate',validation_unit,3600),('start_execution.sh','run',execution_unit,wall_seconds+3600)]:
  file=output/name
  file.write_text('#!/usr/bin/env bash\nsource /data/OpenFOAM/OpenFOAM-9/etc/bashrc\nsource /data/OpenFOAM/blastfoam/etc/bashrc\nset -e\nexec /data/miniconda3/bin/python3 '+shlex.quote(str(Path(__file__).resolve()))+' '+phase+' --package '+shlex.quote(str(output))+'\n')
  starts[name]={'sha256':sha(file),'unit':unit,'root_launch_argv':['systemd-run','--unit='+unit,'--uid=1001','--gid=1001','--property=MemoryMax=4G','--property=CPUQuota=400%','--property=RuntimeMaxSec='+str(limit),'--property=Restart=no','--working-directory='+str(output),'/bin/bash',str(file)]}
 plan['start_scripts']=starts
 save(output/'continuation_preparation.json',plan);return plan
def verify_preparation(package):
 plan=read(package/'continuation_preparation.json');require(not plan.get('synthetic_fixture_only'),'synthetic preparation cannot authorize native validation/execution')
 require(plan['builder_code_sha256']==sha(Path(__file__))and plan['chain_verifier_code_sha256']==sha(Path(chain.__file__)),'continuation execution/validation implementation changed after preparation')
 require(plan['binary_field_reader_sha256']==field_reader(package).reader_code_sha256,'binary reader changed after preparation')
 require(plan['native_binary_layout_record_sha256']==sha(Path(__file__).with_name('native_binary_layout.json')),'operator binary-layout record changed after preparation')
 for name,record in plan['start_scripts'].items():require(sha(package/name)==record['sha256'],'generated start script changed')
 parent=Path(plan['assessment']['parent']);spec=frozen_inputs(package)
 require(sha(package/'specification.json')==plan['assessment']['condition_specification_sha256'],'continuation condition changed')
 require(sha(parent/'run.json')==plan['assessment']['parent_receipt_sha256'],'parent receipt changed')
 parent_terminal(parent,plan['assessment']['parent_unit'])
 original=(parent/'case/system/controlDict').read_text();expected,count=re.subn(r'\bstartFrom\s+startTime\s*;','startFrom latestTime;',original)
 require(count==1 and(package/'run-case/system/controlDict').read_text()==expected,'unapproved control changes')
 require(sha(package/'run-case/system/controlDict')==plan['control_executed_sha256'],'executed control hash changed')
 for row in spec['input_files']:
  if row['path'].startswith(('system/','constant/'))and row['path']!='system/controlDict':
   require(sha(package/'run-case'/row['path'])==row['sha256'],'physical or numerical dictionary changed')
 return plan,spec
def resource_guard(package,own_unit):
 require(os.getuid()==1001,'ordinary chapter3 user required')
 state=props(own_unit);require(active(state)and int(state['MainPID'])==os.getpid(),'predeclared systemd unit must own this validation/execution process')
 root=package.parent;observed=[];reserved=[]
 originals=[('A05-PETN0344-products-v7-hllc','ch3-a05-0344-products-v7-hllc-launch2-20261106.service'),('ERDC-SL99-5-0p11kg-v3-products','ch3-erdc-011-v3-products-20261105.service'),('Beyer1986-Test4-v2-all-sideon','ch3-beyer-all-sideon-queued-20261106.service'),('Denny2022-Corner400g-v1-fullsource-products','ch3-denny-fullsource-queued-20261106.service')]
 for case,unit in originals:
  state=props(unit)
  if not active(state):continue
  q=root/case/'queue.json'
  if q.exists():require(read(q)['state']!='waiting_for_verified_resource_slot','an earlier live queue has an outstanding dispatch reservation')
  reserved.append(unit)
 for path in root.glob('*/continuation_preparation.json'):
  p=read(path)
  if 'validation_unit'not in p:continue
  for unit in [p['validation_unit'],p['execution_unit']]:
   if unit!=own_unit and active(props(unit)):reserved.append(unit)
 ranks=native_processes(root)
 memory=int(next(x.split()[1]for x in Path('/proc/meminfo').read_text().splitlines()if x.startswith('MemAvailable:')))*1024
 require(len(set(reserved))<=1 and len(ranks)<=4 and memory>=4*1024**3,'no verified four-rank resource slot')
 require(shutil.disk_usage(root).free>=6*1024**3,'disk reserve below6GiB')
 return {'observed_at_UTC':utc(),'reserved_other_units':sorted(set(reserved)),'actual_other_native_ranks':ranks,'available_memory_bytes':memory}
def reservation(package,unit):
 class Lock:
  def __enter__(self):
   require(fcntl is not None,'POSIX dispatch lock required')
   self.file=(package.parent/'continuation_dispatch.lock').open('a+b');fcntl.flock(self.file.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
   try:self.observation=resource_guard(package,unit)
   except BaseException:self.file.close();raise
   return self.observation
  def __exit__(self,*_):self.file.close()
 return Lock()
def validate(package):
 plan,spec=verify_preparation(package);folder=package/'checkpoint_validation'
 require(not folder.exists()and not(package/'run.json').exists(),'existing native validation/run attempt refused')
 with reservation(package,plan['validation_unit'])as resource:
  folder.mkdir();receipt={'kind':'native_checkpoint_validation','uid':os.getuid(),'pid':os.getpid(),'started_at_UTC':utc(),
   'passed':False,'checkpoint_time_s':plan['assessment']['checkpoint_time_s'],'condition_specification_sha256':sha(package/'specification.json'),
   'resource_observation':resource,'validator_code_sha256':sha(Path(__file__))}
  save(folder/'receipt.json',receipt)
 try:
  fields=inspect_checkpoint(package/'run-case',spec,receipt['checkpoint_time_s'],field_reader(package));receipt['rank_fields']=fields
  phase=source_phase(package/'run-case',spec)
  commands=[('checkMesh',['mpirun','-np','4','checkMesh','-parallel','-latestTime']),
   ('postProcess',['mpirun','-np','4','postProcess','-parallel','-fields','(p U T e alpha.'+phase+' rho.'+phase+' rho.air)','-latestTime'])]
  receipt['commands']=[]
  for name,argv in commands:
   file=folder/(name+'.log')
   with file.open('wb')as stream:result=subprocess.run(argv,cwd=package/'run-case',stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,timeout=1200)
   item={'argv':argv,'exit_code':result.returncode,'log':file.relative_to(package).as_posix(),'sha256':sha(file)};receipt['commands'].append(item);save(folder/'receipt.json',receipt)
   require(result.returncode==0,'native checkpoint utility failed; preserve this validation attempt')
   if name=='checkMesh':require('Mesh OK'in file.read_text(errors='replace'),'checkpoint native mesh not OK');receipt['native_mesh_command']=item
  require(inspect_checkpoint(package/'run-case',spec,receipt['checkpoint_time_s'],field_reader(package))==fields,'native checkpoint fields changed during validation')
  parent=Path(plan['assessment']['parent']);checks=[]
  for sensor in spec['comparison']['required_sensors']:
   old,_=chain.samples(parent,sensor);new,_=chain.samples(package,sensor);t=receipt['checkpoint_time_s']
   a=old[chain.closest_time(old,t)];b=new[chain.closest_time(new,t)];tolerance=max(1e-6,1e-8*max(abs(a),abs(b)))
   require(abs(a-b)<=tolerance,'native pressure handoff inconsistent: '+sensor)
   checks.append({'sensor':sensor,'time_s':t,'parent_pressure_Pa':a,'checkpoint_pressure_Pa':b,'tolerance_Pa':tolerance})
  source=package/'run-case/postProcessing';target=folder/'initial_sampling'
  require(source.is_dir()and not target.exists(),'missing/ambiguous checkpoint sampling archive')
  source.rename(target)
  receipt['initial_sampling_files']=[{'path':p.relative_to(package).as_posix(),'sha256':sha(p)}for p in sorted(target.rglob('*'))if p.is_file()]
  receipt.update(passed=True,all_four_rank_fields_verified=True,handoff_checks=checks)
 finally:
  receipt['finished_at_UTC']=utc();save(folder/'receipt.json',receipt)
 require(receipt['passed'],'checkpoint validation failed')
 segment={'kind':'native_budget_continuation_execution','parent_run_receipt_sha256':plan['assessment']['parent_receipt_sha256'],
  'condition_specification_sha256':sha(package/'specification.json'),'checkpoint_selection_rule':'latest_complete_common_checkpoint_before_budget_exit',
  'checkpoint_time_s':receipt['checkpoint_time_s'],'eligible_complete_common_checkpoints_s':plan['assessment']['eligible_complete_common_checkpoints_s'],
  'native_checkpoint_validation':{'passed':True,'all_four_rank_fields_verified':True,'receipt_path':'checkpoint_validation/receipt.json','receipt_sha256':sha(folder/'receipt.json')},
  'physical_inputs_unchanged':True,'only_control_change':plan['only_control_change'],'control_executed_sha256':plan['control_executed_sha256'],
  'independent_segment_wall_budget_s':plan['wall_budget_s'],'original_native_budget_unchanged':True,'executor_code_sha256':sha(Path(__file__))}
 save(package/'execution_segment.json',segment);return receipt
def execute(package):
 plan,spec=verify_preparation(package);segment=read(package/'execution_segment.json');proof=read(package/'checkpoint_validation/receipt.json')
 require(proof['passed']and sha(package/'checkpoint_validation/receipt.json')==segment['native_checkpoint_validation']['receipt_sha256'],'checkpoint native validation missing/changed')
 require(not(package/'run.json').exists(),'existing physical segment refused; no implicit retry')
 require(not(package/'run-case/postProcessing').exists(),'unexpected pre-run sampling data; native segment must write its own histories')
 require(inspect_checkpoint(package/'run-case',spec,plan['assessment']['checkpoint_time_s'],field_reader(package))==proof['rank_fields'],'checkpoint changed after native validation')
 with reservation(package,plan['execution_unit'])as resource:
  receipt={'kind':'native_continuation_segment_not_whole_task','case_id':spec['case_id'],'pid':os.getpid(),'uid':os.getuid(),'started_at':time.time(),
   'specification_sha256':sha(package/'specification.json'),'execution_segment_sha256':sha(package/'execution_segment.json'),
   'segment_start_time_s':plan['assessment']['checkpoint_time_s'],'commands':[],'completed':False,'health_failure':None,'resource_observation':resource}
  save(package/'run.json',receipt)
 try:
  log=package/'0-mpirun.log';argv=['mpirun','-np','4','blastFoam','-parallel'];command={'argv':argv,'started_at':time.time(),'log':log.name};receipt['commands'].append(command)
  save(package/'run.json',receipt);deadline=time.monotonic()+plan['wall_budget_s']
  with log.open('wb')as stream:
   process=subprocess.Popen(argv,cwd=package/'run-case',stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
   offset=0;tail=''
   try:
    while process.poll()is None:
     time.sleep(.5)
     with log.open('rb')as source:source.seek(offset);block=source.read();offset=source.tell()
     tail=(tail+block.decode(errors='replace'))[-30000:]
     times=re.findall(r'^Time = ([-+\deE.]+)',tail,re.M)
     if times:receipt['observed_time_s']=float(times[-1])
     if any(float(x)<=0 for x in re.findall(r'min\(T\):\s*([-+\deE.]+)',tail)):receipt['health_failure']='nonpositive_temperature_native_log'
     elif re.search(r'FOAM FATAL|\b(?:nan|inf)\b|^\s*(?:\[\d+\]\s*)?Floating point exception(?:\s|$)',tail,re.I|re.M):receipt['health_failure']='fatal_or_nonfinite_native_log'
     if shutil.disk_usage(package).free<2*1024**3:receipt['stop_reason']='disk_reserve'
     if time.monotonic()>deadline:receipt['stop_reason']='wall_budget'
     save(package/'run.json',receipt)
     if receipt['health_failure']or receipt.get('stop_reason'):os.killpg(process.pid,signal.SIGTERM);break
   finally:
    if process.poll()is None:
     try:process.wait(timeout=20)
     except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL)
    code=process.wait()
  command.update(exit_code=code,finished_at=time.time(),sha256=sha(log))
  ended=False;latest=None
  with log.open(errors='replace')as stream:
   for line in stream:
    if line.strip()=='End':ended=True
    match=re.match(r'^Time = ([-+\deE.]+)',line)
    if match:latest=float(match[1])
    if any(float(x)<=0 for x in re.findall(r'min\(T\):\s*([-+\deE.]+)',line)):receipt['health_failure']='nonpositive_temperature_native_log'
    elif re.search(r'FOAM FATAL|\b(?:nan|inf)\b|^\s*(?:\[\d+\]\s*)?Floating point exception(?:\s|$)',line,re.I):receipt['health_failure']='fatal_or_nonfinite_native_log'
  receipt['completed']=code==0 and ended and latest is not None and latest>=spec['comparison']['window_s'][1]-1e-10 and not receipt['health_failure']and not receipt.get('stop_reason')
 finally:
  receipt['finished_at']=time.time();save(package/'run.json',receipt)
 return receipt
def main():
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='phase',required=True)
 for name in ['assess','prepare']:
  q=sub.add_parser(name);q.add_argument('--parent',type=Path,required=True);q.add_argument('--parent-unit',required=True)
  if name=='prepare':
   q.add_argument('--output',type=Path,required=True);q.add_argument('--validation-unit',required=True);q.add_argument('--execution-unit',required=True);q.add_argument('--wall-seconds',type=int,default=7*86400)
 for name in ['validate','run']:
  q=sub.add_parser(name);q.add_argument('--package',type=Path,required=True)
 a=p.parse_args();require(os.name=='posix'and os.getuid()==1001,'Linux ordinary chapter3 user required')
 if a.phase=='assess':result=assess(a.parent.resolve(),a.parent_unit)
 elif a.phase=='prepare':result=prepare(a.parent.resolve(),a.parent_unit,a.output.resolve(),a.validation_unit,a.execution_unit,a.wall_seconds)
 elif a.phase=='validate':result=validate(a.package.resolve())
 else:result=execute(a.package.resolve())
 print(json.dumps(result))
if __name__=='__main__':
 try:main()
 except GuardError as error:
  print(json.dumps({'status':'guard_refused_no_new_solver_dispatched','reason':str(error)}));raise SystemExit(3)
