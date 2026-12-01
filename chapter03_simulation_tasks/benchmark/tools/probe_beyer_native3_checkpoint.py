"""Prospective C4 checkpoint readback; no production restart or integration."""
import datetime,hashlib,json,os,re,shutil,subprocess
from pathlib import Path
import native_checkpoint_state as state
from continuation_foam_fields_snapshot import read_field
ROOT=Path('/data/chapter3-agent-development/supplement-20261105')
PARENT=ROOT/'Beyer1986-Test4-v2-all-sideon-local2'
OUT=ROOT/'Beyer-native3-checkpoint005-probe-20261106'
TIME=.005
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def pressure(case,sensor):
 found=[]
 for f in sorted((case/'postProcessing'/sensor).glob('*/p')):
  prefix=b''
  with f.open('rb')as stream:
   for line in stream:
    prefix+=line
    if not line.strip()or line.lstrip().startswith(b'#'):continue
    row=line.split();assert len(row)==2
    t,p=map(float,row)
    if abs(t-TIME)<=1e-10:
     found.append({'sensor_id':sensor,'time_s':t,'pressure_absolute_Pa':p,'source_file':str(f),'native_row':line.decode().strip(),'prefix_through_row_sha256':hashlib.sha256(prefix).hexdigest()});break
    if t>TIME+1e-10:break
 assert len(found)==1,(sensor,found)
 return found[0]
def main():
 assert os.getuid()==1001 and not OUT.exists()
 policy=json.loads(Path('/tmp/prospective_validation_policy.json').read_text())
 for name in ['native_checkpoint_state.py','continuation_foam_fields_snapshot.py']:assert sha(Path('/tmp',name))==policy['code_sha256'][name]
 assert sha(PARENT/'specification.json')=='9b7133877b7c0d6d71bfd6c5d47351ba386e1204a8b7f028df4a069665af47d2'
 spec=json.loads((PARENT/'specification.json').read_text());run=json.loads((PARENT/'run.json').read_text())
 assert run.get('finished_at')is None and run.get('health_failure')is None and run.get('observed_time_s',0)>TIME
 for group,root in [('input_files',PARENT/'case'),('package_code',PARENT),('source_files',PARENT)]:
  for row in spec[group]:assert sha(root/row['path'])==row['sha256']
 solver=Path('/data/OpenFOAM/blastfoam/bin/blastFoam');assert sha(solver)=='b306f434185a85a6effcfa2ed5972ae6ed6220657b8747d9b4ab978f89668e00'
 reader=lambda p:read_field(p,binary_layout={'byte_order':'little','label_bits':32,'scalar_bits':64})
 live=PARENT/'run-case';ranks=state.inspect(live,spec,TIME,reader)
 source,residual=state.condition(live,spec);assert source=='c4'
 source_files=[p for folder in ['constant','system']for p in(live/folder).rglob('*')if p.is_file()]
 for rank in ranks:
  for folder in ['constant',rank['directory']]:source_files.extend(p for p in(live/f"processor{rank['processor']}"/folder).rglob('*')if p.is_file())
 for p in source_files:assert p.resolve().is_relative_to(live.resolve())
 original=[{'path':p.relative_to(live).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}for p in sorted(source_files)]
 expected=[pressure(live,sensor)for sensor in spec['comparison']['required_sensors']];assert len(expected)==19
 OUT.mkdir();baseline=OUT/'baseline-case';baseline.mkdir()
 for row in original:
  p=live/row['path'];q=baseline/row['path'];q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q);assert sha(q)==row['sha256']
 for row in original:assert sha(live/row['path'])==row['sha256']
 snapshot={'kind':'first_positive_C4_checkpoint_snapshot_not_accuracy_evaluation','created_at_UTC':utc(),'source_package':str(PARENT),'condition_specification_sha256':sha(PARENT/'specification.json'),'checkpoint_time_s':TIME,'files':original,'original_rank_fields':ranks,'original_native_pressure_at_checkpoint':expected,'policy_frozen_before_this_checkpoint_was_read':True,'checkpoint_used_to_develop_policy':False,'state_verifier_sha256':sha(Path('/tmp/native_checkpoint_state.py'))}
 save(OUT/'snapshot.json',snapshot);shutil.copy2(PARENT/'specification.json',OUT/'specification.json')
 probe=OUT/'readback-case';shutil.copytree(baseline,probe)
 control=probe/'system/controlDict';text=control.read_text();last=text.rfind('}');assert last>text.index('functions')and not text[last+1:].strip()
 control.write_text(text[:last]+'\n nativeCheckpointReadback { type writeObjects; libs ("libutilityFunctionObjects.so"); objects (e p U T rho rhoE rhoU rho.c4 rho.air alpha.c4); writeControl timeStep; writeInterval 1; }\n'+text[last:])
 report={'kind':'prospective_new_C4_checkpoint_native_readback_not_budget_continuation','started_at_UTC':utc(),'passed':False,'checkpoint_time_s':TIME,'source_case_id':spec['case_id'],'source_package':str(PARENT),'state_verifier_sha256':snapshot['state_verifier_sha256'],'prospective_policy_sha256':sha(Path('/tmp/prospective_validation_policy.json')),'checkpoint_used_to_develop_policy':False,'production_restart_or_time_integration':False,'benchmark_accuracy_APE_MAPE_computed':False,'commands':[]}
 save(OUT/'receipt.json',report)
 try:
  for name,argv in [('mesh',['mpirun','-np','4','checkMesh','-parallel','-latestTime']),('native-readback',['mpirun','-np','4','blastFoam','-parallel','-postProcess','-latestTime'])]:
   log=OUT/(name+'.log');environment=dict(os.environ)
   if name=='mesh':environment.pop('OMPI_MCA_mca_base_env_list',None)
   with log.open('wb')as f:r=subprocess.run(argv,cwd=probe,env=environment,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,timeout=900)
   command={'argv':argv,'exit_code':r.returncode,'log':log.name,'sha256':sha(log)};report['commands'].append(command);save(OUT/'receipt.json',report)
   text=log.read_text(errors='replace');assert r.returncode==0 and not re.search(r'FOAM FATAL|Trying to compile|\bnan\b',text,re.I),text[-5000:]
   if name=='mesh':assert 'Mesh OK'in text
   else:
    times=[float(t)for t in re.findall(r'^Time = ([-+\deE.]+)',text,re.M)]
    assert times and all(abs(t-TIME)<=1e-10 for t in times)and 'Calculating Fluxes'not in text and re.search(r'^End\s*$',text,re.M)
  compared=state.compare(baseline,probe,spec,TIME,reader);save(OUT/'state_readback.json',compared);report['state_readback_sha256']=sha(OUT/'state_readback.json');assert compared['passed'],'native conserved state or active-phase density failed'
  handoffs=[]
  for row in expected:
   new=pressure(probe,row['sensor_id']);a=row['pressure_absolute_Pa'];b=new['pressure_absolute_Pa'];tolerance=max(1e-6,1e-8*max(abs(a),abs(b)))
   handoffs.append({'sensor_id':row['sensor_id'],'time_s':TIME,'original_absolute_pressure_Pa':a,'readback_absolute_pressure_Pa':b,'absolute_difference_Pa':abs(a-b),'tolerance_Pa':tolerance,'passed':abs(a-b)<=tolerance})
  save(OUT/'pressure_handoffs.json',{'kind':'native_IO_continuity_not_experimental_APE_MAPE','rows':handoffs,'all_required_sensors_checked':True,'accuracy_MAPE_computed':False});report['pressure_handoff_sha256']=sha(OUT/'pressure_handoffs.json');assert len(handoffs)==19 and all(r['passed']for r in handoffs)
  for row in original:assert sha(live/row['path'])==sha(baseline/row['path'])==row['sha256']
  after=json.loads((PARENT/'run.json').read_text());assert after.get('finished_at')is None and after.get('health_failure')is None
  report.update(passed=True,all_original_checkpoint_bytes_unchanged=True,all_required_sensor_handoffs=19,all_four_rank_stored_state_checked=True,represented_cell_count=sum(r['represented_cells_or_uniform_values']for r in compared['ranks']),production_parent_operated=False)
 except BaseException as error:report['failure']=str(error);raise
 finally:report['finished_at_UTC']=utc();save(OUT/'receipt.json',report)
 print(json.dumps({'passed':report['passed'],'receipt_path':str(OUT/'receipt.json'),'receipt_sha256':sha(OUT/'receipt.json')}))
if __name__=='__main__':main()
