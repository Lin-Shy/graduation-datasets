"""Native-v3 separate preparation/validation/execution of a healthy budget restart.

No live attempt is stopped. No numerical/material/geometry input is repaired.
Validation and execution require their predeclared ordinary-user systemd units.
"""
import argparse, datetime, hashlib, importlib.util, json, math, os, re, shlex, shutil, signal, subprocess, sys, time
try:import fcntl
except ImportError:fcntl=None
from pathlib import Path
import score_native_continuation_chain_v3 as chain
import native_checkpoint_state as native_state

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
  matching=(str(parent)in command or(process/'cwd').resolve()==parent)and any(name in command for name in ['run_reference_supplement.py','budget_continuation.py','budget_continuation_native_v3.py'])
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
 try:return native_state.inspect(case,spec,checkpoint,read_field)
 except native_state.StateError as error:
  if any(token in str(error)for token in ['nonfinite','nonpositive','volume fraction']):raise PhysicalStateError(str(error))from error
  raise GuardError(str(error))from error

CACHE_SHA='d54bb85ac29981c7d7e99f3021f92776cd4883484d82df260a7e1d5acf92e3dd'
def existing_cache(parent):
 candidates=[]
 for root in [parent/'runtime_cache',parent/'run-case/dynamicCode']:
  if root.exists():
   for p in root.rglob('libphaseFluid_basic_const_eConst_JWL_specie*.so'):
    if p.is_file()and p.resolve().is_relative_to(parent.resolve())and sha(p)==CACHE_SHA:candidates.append(p)
 require(candidates,'original verified native generic JWL runtime cache missing; never compile or repair a library here')
 return sorted(candidates)[0]

def solver_environment(package,plan):
 cache=(package/plan['native_runtime_cache']['path']).resolve()
 require(cache.is_relative_to(package.resolve())and plan['native_runtime_cache']['sha256']==CACHE_SHA,'unsafe/unverified runtime cache binding')
 require(cache.is_file()and sha(cache)==CACHE_SHA,'original native JWL cache changed')
 environment=dict(os.environ)
 environment['OMPI_MCA_mca_base_env_list']='LD_PRELOAD='+str(cache)
 return environment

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
  if file.is_file()or file.is_symlink():require(file.resolve().is_relative_to(root),'external source link refused')
 shutil.copytree(source,target)
def prepare(parent,unit,output,validation_unit,execution_unit,wall_seconds):
 assessment=assess(parent,unit);spec=read(parent/'specification.json');cache=existing_cache(parent)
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
 cache_dir=output/'runtime_cache';cache_dir.mkdir();shutil.copy2(cache,cache_dir/cache.name)
 plan={'kind':'separate_budget_continuation_preparation','prepared_at_UTC':utc(),'assessment':assessment,
  'synthetic_fixture_only':bool(assessment.get('synthetic_fixture_only')),
  'validation_unit':validation_unit,'execution_unit':execution_unit,'wall_budget_s':wall_seconds,
  'mpi_ranks':4,'memory_limit_GiB':4,'CPU_quota_percent':400,'minimum_free_disk_GiB':6,
  'control_original_sha256':sha(parent/'case/system/controlDict'),'control_executed_sha256':sha(control),
  'only_control_change':'startFrom startTime -> latestTime','frozen_condition_unchanged':True,
  'source_initialization_note':'retained original t=0 source audit, not a new source injection at checkpoint',
  'checkpoint_validation_schema':native_state.SCHEMA,
  'native_state_verifier_sha256':sha(Path(native_state.__file__)),
  'native_runtime_cache':{'path':'runtime_cache/'+cache.name,'sha256':CACHE_SHA,'source':str(cache),'compiled_or_modified':False},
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
 require(plan['checkpoint_validation_schema']==native_state.SCHEMA and plan['native_state_verifier_sha256']==sha(Path(native_state.__file__)),'native state verification policy changed')
 solver_environment(package,plan)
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
 plan,spec=verify_preparation(package);folder=package/'checkpoint_validation';probe=package/'native_read_probe_case'
 require(not folder.exists()and not probe.exists()and not(package/'run.json').exists(),'existing validation/readback/run attempt refused')
 with reservation(package,plan['validation_unit'])as resource:
  folder.mkdir();receipt={'kind':'native_checkpoint_validation','schema':native_state.SCHEMA,'uid':os.getuid(),'pid':os.getpid(),'started_at_UTC':utc(),
   'passed':False,'checkpoint_time_s':plan['assessment']['checkpoint_time_s'],'condition_specification_sha256':sha(package/'specification.json'),
   'resource_observation':resource,'validator_code_sha256':sha(Path(__file__)),
   'native_state_verifier_sha256':sha(Path(native_state.__file__)),
   'native_runtime_cache_sha256':CACHE_SHA,'original_failed_strict_diagnostic_relabelled':False}
  save(folder/'receipt.json',receipt)
 try:
  fields=inspect_checkpoint(package/'run-case',spec,receipt['checkpoint_time_s'],field_reader(package));receipt['rank_fields']=fields
  safe_copytree(package/'run-case',probe,package.resolve())
  control=probe/'system/controlDict';original=control.read_text();last=original.rfind('}')
  require('functions'in original and last>original.index('functions')and not original[last+1:].strip(),'unexpected function dictionary layout')
  phase=source_phase(package/'run-case',spec)
  diagnostics='\n checkpointReadback { type writeObjects; libs ("libutilityFunctionObjects.so"); objects (e p U T rho rhoE rhoU rho.'+phase+' rho.air alpha.'+phase+'); writeControl timeStep; writeInterval 1; }\n'
  control.write_text(original[:last]+diagnostics+original[last:])
  receipt['readback_probe_control_sha256']=sha(control)
  receipt['probe_scope']='separate exact checkpoint copy; native full solver postProcess only; no integration; production control unchanged'
  commands=[('checkMesh',['mpirun','-np','4','checkMesh','-parallel','-latestTime']),
   ('native-readback',['mpirun','-np','4','blastFoam','-parallel','-postProcess','-latestTime'])]
  receipt['commands']=[]
  for name,argv in commands:
   file=folder/(name+'.log');environment=solver_environment(package,plan)
   if name=='checkMesh':environment.pop('OMPI_MCA_mca_base_env_list',None)
   with file.open('wb')as stream:result=subprocess.run(argv,cwd=probe,env=environment,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,timeout=1200)
   item={'argv':argv,'exit_code':result.returncode,'log':file.relative_to(package).as_posix(),'sha256':sha(file)}
   receipt['commands'].append(item);save(folder/'receipt.json',receipt)
   text=file.read_text(errors='replace')
   require(result.returncode==0 and not re.search(r'FOAM FATAL|Trying to compile|\bnan\b',text,re.I),'native checkpoint command failed or attempted compilation')
   if name=='checkMesh':require('Mesh OK'in text,'checkpoint native mesh not OK');receipt['native_mesh_command']=item
   else:
    times=[float(x)for x in re.findall(r'^Time = ([-+\deE.]+)',text,re.M)]
    require(times and all(abs(t-receipt['checkpoint_time_s'])<=1e-10 for t in times)and 'Calculating Fluxes'not in text and re.search(r'^End\s*$',text,re.M),'not a zero-integration native readback')
    receipt['native_constitutive_readback_command']=item
  try:state=native_state.compare(package/'run-case',probe,spec,receipt['checkpoint_time_s'],field_reader(package))
  except native_state.StateError as error:raise PhysicalStateError(str(error))from error
  state_file=folder/'native_state_readback.json';save(state_file,state)
  receipt['native_state_readback']={'path':state_file.relative_to(package).as_posix(),'sha256':sha(state_file),'passed':state['passed'],'schema':state['schema']}
  save(folder/'receipt.json',receipt)
  require(state['passed'],'native stored conserved state/readback continuity failed')
  require(inspect_checkpoint(package/'run-case',spec,receipt['checkpoint_time_s'],field_reader(package))==fields,'production checkpoint fields changed during independent readback')
  parent=Path(plan['assessment']['parent']);checks=[]
  # Read the actual native postProcess output in the independent probe directory.
  for sensor in spec['comparison']['required_sensors']:
   old,_=chain.samples(parent,sensor);new,_=chain.samples_from_case(probe,sensor);t=receipt['checkpoint_time_s']
   a=old[chain.closest_time(old,t)];b=new[chain.closest_time(new,t)];tolerance=max(1e-6,1e-8*max(abs(a),abs(b)))
   require(abs(a-b)<=tolerance,'native pressure handoff inconsistent: '+sensor)
   checks.append({'sensor':sensor,'time_s':t,'parent_pressure_Pa':a,'checkpoint_pressure_Pa':b,'tolerance_Pa':tolerance})
  source=probe/'postProcessing';target=folder/'initial_sampling'
  require(source.is_dir()and not target.exists(),'missing/ambiguous native sampling archive')
  source.rename(target)
  receipt['initial_sampling_files']=[{'path':p.relative_to(package).as_posix(),'sha256':sha(p)}for p in sorted(target.rglob('*'))if p.is_file()]
  receipt.update(passed=True,all_four_rank_fields_verified=True,handoff_checks=checks,
   production_checkpoint_unchanged=True,all_cells_retained_for_conserved_state_and_phase_mass=True)
 finally:
  receipt['finished_at_UTC']=utc();save(folder/'receipt.json',receipt)
 require(receipt['passed'],'checkpoint validation failed')
 segment={'kind':'native_budget_continuation_execution','parent_run_receipt_sha256':plan['assessment']['parent_receipt_sha256'],
  'condition_specification_sha256':sha(package/'specification.json'),'checkpoint_selection_rule':'latest_complete_common_checkpoint_before_budget_exit',
  'checkpoint_time_s':receipt['checkpoint_time_s'],'eligible_complete_common_checkpoints_s':plan['assessment']['eligible_complete_common_checkpoints_s'],
  'native_checkpoint_validation':{'passed':True,'all_four_rank_fields_verified':True,'receipt_path':'checkpoint_validation/receipt.json','receipt_sha256':sha(folder/'receipt.json'),'schema':native_state.SCHEMA},
  'physical_inputs_unchanged':True,'only_control_change':plan['only_control_change'],'control_executed_sha256':plan['control_executed_sha256'],
  'independent_segment_wall_budget_s':plan['wall_budget_s'],'original_native_budget_unchanged':True,'executor_code_sha256':sha(Path(__file__)),
  'checkpoint_validation_schema':native_state.SCHEMA,'native_state_verifier_sha256':sha(Path(native_state.__file__)),
  'native_runtime_cache_sha256':CACHE_SHA,'original_native_cache_loaded_without_compilation':True}
 save(package/'execution_segment.json',segment);return receipt

def execute(package):
 plan,spec=verify_preparation(package);segment=read(package/'execution_segment.json');proof=read(package/'checkpoint_validation/receipt.json')
 require(proof['passed']and sha(package/'checkpoint_validation/receipt.json')==segment['native_checkpoint_validation']['receipt_sha256'],'checkpoint native validation missing/changed')
 require(not(package/'run.json').exists(),'existing physical segment refused; no implicit retry')
 require(not(package/'run-case/postProcessing').exists(),'unexpected pre-run sampling data; native segment must write its own histories')
 require(inspect_checkpoint(package/'run-case',spec,plan['assessment']['checkpoint_time_s'],field_reader(package))==proof['rank_fields'],'checkpoint changed after native validation')
 with reservation(package,plan['execution_unit'])as resource:
  receipt={'kind':'native_continuation_segment_not_whole_task','checkpoint_validation_schema':native_state.SCHEMA,'native_runtime_cache_sha256':CACHE_SHA,'case_id':spec['case_id'],'pid':os.getpid(),'uid':os.getuid(),'started_at':time.time(),
   'specification_sha256':sha(package/'specification.json'),'execution_segment_sha256':sha(package/'execution_segment.json'),
   'segment_start_time_s':plan['assessment']['checkpoint_time_s'],'commands':[],'completed':False,'health_failure':None,'resource_observation':resource}
  save(package/'run.json',receipt)
 try:
  log=package/'0-mpirun.log';argv=['mpirun','-np','4','blastFoam','-parallel'];command={'argv':argv,'started_at':time.time(),'log':log.name};receipt['commands'].append(command)
  save(package/'run.json',receipt);deadline=time.monotonic()+plan['wall_budget_s']
  with log.open('wb')as stream:
   process=subprocess.Popen(argv,cwd=package/'run-case',env=solver_environment(package,plan),stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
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
