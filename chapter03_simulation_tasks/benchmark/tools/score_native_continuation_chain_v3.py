"""Validate terminal segments and score their complete canonical pressure history.

This does not execute or restart any simulation. Original receipts are immutable;
the derived receipt is explicitly an evaluation artifact, never a native run.
"""
import argparse, csv, hashlib, importlib.util, json, math, re, shutil, sys
from pathlib import Path
import native_checkpoint_state as state_policy

class ChainError(ValueError):pass
def require(value,message):
 if not value:raise ChainError(message)
def read(path):return json.loads(path.read_text(encoding='utf8'))
def sha(path):
 h=hashlib.sha256()
 with path.open('rb')as stream:
  while block:=stream.read(1024*1024):h.update(block)
 return h.hexdigest()
def save(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def terminal_archive(evidence):
 manifest=read(evidence/'terminal_archive_manifest.json');receipt=read(evidence/'run.json')
 require(receipt==manifest['terminal_receipt']and receipt.get('finished_at'),'missing/inconsistent terminal receipt')
 listed={r['path']for r in manifest['files']}
 require({'run.json','specification.json'}.issubset(listed),'terminal archive omits identity files')
 for file in(evidence/'run-case/postProcessing').rglob('*'):
  if file.is_file():require(file.relative_to(evidence).as_posix()in listed,'unlisted native observation file')
 if(evidence/'execution_segment.json').exists():require('execution_segment.json'in listed,'unlisted continuation record')
 require(any('blastFoam'in c.get('argv',[])for c in receipt.get('commands',[])),'missing native solver command')
 native_times=[]
 for row in manifest['files']:
  path=(evidence/row['path']).resolve()
  require(path.is_relative_to(evidence.resolve())and path.is_file()and sha(path)==row['sha256'],'archive file/hash mismatch: '+row['path'])
 for command in receipt.get('commands',[]):
  log=evidence/command['log']
  require(command['log']in listed and log.is_file()and command.get('sha256')==sha(log),'unauthenticated native command log')
  code=command.get('exit_code');budget_last=(receipt.get('stop_reason')=='wall_budget'and command is receipt['commands'][-1])
  require(code==0 or(budget_last and code in(-15,-9,143,137)),'unexplained native command failure')
  native='blastFoam'in command.get('argv',[]);ended=False;max_time=None
  with log.open(errors='replace')as stream:
   for line in stream:
    bad=(re.search(r'FOAM FATAL|\b(?:nan|inf)\b|^\s*(?:\[\d+\]\s*)?Floating point exception(?:\s|$)',line,re.I)
         or any(float(x)<=0 for x in re.findall(r'min\(T\):\s*([-+\deE.]+)',line)))
    require(not bad,'native health failure in a segment, including discarded tail')
    if native:
     match=re.match(r'^Time = ([-+\deE.]+)',line)
     if match:
      value=float(match[1]);native_times.append(value);max_time=value if max_time is None else max(max_time,value)
     if line.strip()=='End':ended=True
  if native and receipt.get('completed'):
   end=read(evidence/'specification.json')['comparison']['window_s'][1]
   require(ended and max_time is not None and max_time>=end-1e-10,'completed marker lacks native full-window End evidence')
 require(receipt.get('health_failure')is None,'unhealthy segment')
 require(native_times,'no native solver time evidence')
 return receipt,sorted(set(native_times))
def samples(evidence,sensor):
 return samples_from_case(evidence/'run-case',sensor)

def samples_from_case(case,sensor):
 values={};sources=[]
 for file in sorted((case/'postProcessing'/sensor).glob('*/p')):
  sources.append({'path':str(file),'sha256':sha(file)})
  for number,line in enumerate(file.read_text().splitlines(),1):
   if not line.strip()or line.lstrip().startswith('#'):continue
   try:
    row=[float(x)for x in line.split()]
    require(len(row)==2 and all(math.isfinite(x)for x in row),'nonfinite/malformed row')
    t,p=row;require(t not in values or values[t]==p,'conflicting duplicate native time');values[t]=p
   except(ValueError,ChainError)as error:raise ChainError(f'{file}:{number}: {error}')from error
 require(values,'missing required sensor '+sensor)
 return values,sources
def closest_time(values,target):
 key=min(values,key=lambda x:abs(x-target));require(abs(key-target)<=1e-10,'missing native handoff sample')
 return key
def require_native_step_coverage(values,native_times,lo,hi):
 keys=sorted(values);index=0
 for step in native_times:
  if step<lo-1e-10 or step>hi+1e-10:continue
  while index<len(keys)and keys[index]<step-1e-10:index+=1
  require(index<len(keys)and abs(keys[index]-step)<=1e-10,'missing native time-step sensor sample inside retained interval')
def verify(plan,inputs,allow_synthetic=False):
 spec=read(inputs/'specification.json');condition_sha=sha(inputs/'specification.json')
 require(plan['condition_specification_sha256']==condition_sha,'condition changed')
 require(plan['expected_fixed_APE_denominator']==len(spec['comparison']['reference_rows']),'fixed comparison denominator changed')
 require(plan.get('boundary_absolute_tolerance_Pa')==1e-6 and plan.get('boundary_relative_tolerance')==1e-8,'boundary verification tolerances changed')
 segments=plan['segments'];require(len(segments)>=2,'continuation chain requires at least two actual segments')
 synthetic=plan.get('synthetic_fixture_only')is True
 require(not synthetic or allow_synthetic,'synthetic fixtures are not physical evaluation evidence')
 receipts=[];native_step_times=[];starts=[spec['comparison']['window_s'][0]];evidence_paths=[];provenance=[]
 for index,row in enumerate(segments):
  evidence=Path(row['evidence']).resolve();receipt,native_times=terminal_archive(evidence)
  require(bool(receipt.get('synthetic_fixture_only'))==synthetic,'mixed synthetic and physical evidence')
  require(sha(evidence/'terminal_archive_manifest.json')==row['terminal_manifest_sha256'],'terminal manifest changed')
  require(receipt['specification_sha256']==condition_sha and sha(evidence/'specification.json')==condition_sha,'segment condition differs')
  require(receipt['case_id']==spec['case_id'],'segment case differs')
  if index<len(segments)-1:
   require(not receipt.get('completed')and receipt.get('stop_reason')=='wall_budget','only healthy authenticated budget stops may precede continuation')
  else:
   require(receipt.get('completed')is True and not receipt.get('stop_reason'),'final segment did not complete')
  if index:
   file=evidence/'execution_segment.json';require(file.exists(),'missing native continuation execution evidence')
   segment=read(file);require(receipt.get('execution_segment_sha256')==sha(file),'unbound continuation execution record')
   require(segment['parent_run_receipt_sha256']==sha(evidence_paths[-1]/'run.json'),'wrong parent attempt')
   require(segment['condition_specification_sha256']==condition_sha,'continuation source condition changed')
   require(segment['checkpoint_selection_rule']=='latest_complete_common_checkpoint_before_budget_exit','result-dependent checkpoint selection')
   checkpoint=float(segment['checkpoint_time_s']);eligible=segment['eligible_complete_common_checkpoints_s']
   require(eligible and checkpoint==max(eligible)and starts[-1]<checkpoint<spec['comparison']['window_s'][1],'invalid checkpoint handoff')
   require(native_step_times[-1][-1]>=checkpoint-1e-10,'parent native log did not reach checkpoint')
   validation=segment.get('native_checkpoint_validation',{})
   require(validation.get('passed')is True and validation.get('all_four_rank_fields_verified')is True,'native checkpoint not validated')
   proof_path=(evidence/validation['receipt_path']).resolve()
   require(proof_path.is_relative_to(evidence)and sha(proof_path)==validation['receipt_sha256'],'checkpoint native proof missing/changed')
   listed={r['path']for r in read(evidence/'terminal_archive_manifest.json')['files']}
   require(proof_path.relative_to(evidence).as_posix()in listed,'unlisted checkpoint validation proof')
   proof=read(proof_path);require(proof.get('passed')is True and proof.get('uid')==1001,'checkpoint validation failed')
   require(segment.get('checkpoint_validation_schema')=='native_checkpoint_conserved_readback_v3'and proof.get('schema')=='native_checkpoint_conserved_readback_v3','missing native-v3 full constitutive readback')
   state_ref=proof.get('native_state_readback',{});state_path=(evidence/state_ref.get('path','')).resolve()
   require(state_path.is_relative_to(evidence)and state_ref.get('path')in listed and sha(state_path)==state_ref.get('sha256'),'missing/changed state readback evidence')
   state=read(state_path)
   require(state.get('schema')=='native_checkpoint_conserved_readback_v3'and state.get('passed')is True and state.get('all_cells_retained_for_conserved_state_and_phase_mass')is True,'conserved state readback failed')
   expected_policy_sha=sha(Path(state_policy.__file__))
   require(segment.get('native_state_verifier_sha256')==proof.get('native_state_verifier_sha256')==expected_policy_sha,'native state policy code binding changed')
   phase_file=inputs/'case/constant/phaseProperties';phase_hash=next((r['sha256']for r in spec['input_files']if r['path']=='constant/phaseProperties'),None)
   require(phase_hash is not None and sha(phase_file)==phase_hash,'frozen phase dictionary changed')
   expected_phase,residual=state_policy.condition(inputs/'case',spec)
   require(state.get('source_phase')==expected_phase and state.get('native_residualAlpha')==residual,'state residual fractions differ from frozen native condition')
   require(state.get('relative_tolerance')==1e-8 and state.get('absolute_tolerances')=={'p':1e-6,'T':1e-8,'rho':1e-10,'rhoE':1e-6,'rhoU':1e-10,'U':1e-10,'alpha':1e-12,'phase_density':1e-10,'phase_partial_density':1e-10,'e':1e-8},'state readback tolerance changed')
   require({r['processor']for r in state['ranks']}=={0,1,2,3},'missing native readback rank')
   phase=state['source_phase'];expected_vars={'p','T','rho','rhoE','rhoU','U','alpha.'+phase,'partial_density.'+phase,'partial_density.air','active_raw_density.'+phase,'active_raw_density.air'}
   for rank in state['ranks']:
    require(re.fullmatch(r'[0-9a-f]{64}',rank.get('native_e_sha256',''))is not None,'missing native reconstructed internal energy evidence')
    require({r['variable']for r in rank['comparisons']}==expected_vars and len(rank['comparisons'])==len(expected_vars),'missing state readback variable')
    require(all(r['passed']and r['failed_values']==0 and r['max_error_to_tolerance_ratio']<=1 for r in rank['comparisons']),'state component failed')
    count=rank.get('represented_cells_or_uniform_values');require(isinstance(count,int)and count>0,'missing represented state population')
    for row in rank['comparisons']:
     name=row['variable'];key='alpha'if name.startswith('alpha.')else'phase_partial_density'if name.startswith('partial_density.')else'phase_density'if name.startswith('active_raw_density.')else name
     require(row.get('absolute_tolerance')==state_policy.ABSOLUTE[key]and row.get('relative_tolerance')==state_policy.RELATIVE,'component state tolerance changed')
     expected_count=count*(3 if name in ['U','rhoU']else 1)
     require((0<=row['compared_values']<=count)if name.startswith('active_raw_density.')else row['compared_values']==expected_count,'reduced conserved state population')
    phases=rank.get('phase_diagnostics',[])
    require({r.get('phase')for r in phases}=={phase,'air'}and len(phases)==2,'missing phase state diagnostics')
    for row in phases:
     require(row.get('all_phase_partial_densities_checked')is True and row['active_cells']+row['below_residual_cells']==count,'missing phase mass population')
     raw=next(r for r in rank['comparisons']if r['variable']=='active_raw_density.'+row['phase'])
     require(raw['compared_values']==row['active_cells'],'inconsistent active-phase population')
   command=proof.get('native_constitutive_readback_command',{});native_log=(evidence/command.get('log','')).resolve()
   require(command.get('exit_code')==0 and command.get('log')in listed and native_log.is_relative_to(evidence)and sha(native_log)==command.get('sha256'),'native solver readback log missing/changed')
   argv=command.get('argv',[]);require('blastFoam'in argv and '-postProcess'in argv and '-parallel'in argv and '-latestTime'in argv,'not full native solver readback')
   text=native_log.read_text(errors='replace');require('Calculating Fluxes'not in text and 'FOAM FATAL'not in text and 'Trying to compile'not in text and re.search(r'^End\s*$',text,re.M),'readback native failure or integration')
   times=[float(x)for x in re.findall(r'^Time = ([-+\deE.]+)',text,re.M)];require(times and all(abs(t-checkpoint)<=1e-10 for t in times),'wrong native readback time')
   require(proof.get('production_checkpoint_unchanged')is True and proof.get('all_cells_retained_for_conserved_state_and_phase_mass')is True,'production state preservation missing')
   require(segment.get('native_runtime_cache_sha256')=='d54bb85ac29981c7d7e99f3021f92776cd4883484d82df260a7e1d5acf92e3dd'and segment.get('original_native_cache_loaded_without_compilation')is True,'unverified native runtime cache')

   require({r['processor']for r in proof['rank_fields']}=={0,1,2,3}and all(r['files']for r in proof['rank_fields']),'checkpoint four-rank field proof missing')
   require(proof['checkpoint_time_s']==checkpoint and proof['condition_specification_sha256']==condition_sha,'checkpoint validation identity changed')
   mesh_command=proof['native_mesh_command'];mesh_log=evidence/mesh_command['log']
   require(mesh_log.resolve().is_relative_to(evidence)and mesh_command['log']in listed,'unlisted/unsafe checkpoint mesh log')
   require(mesh_command['exit_code']==0 and sha(mesh_log)==mesh_command['sha256']and 'Mesh OK'in mesh_log.read_text(errors='replace'),'checkpoint lacks native mesh validation')
   require(segment.get('physical_inputs_unchanged')is True and segment.get('only_control_change')=='startFrom startTime -> latestTime','unapproved physical/control change')
   starts.append(checkpoint)
  evidence_paths.append(evidence);receipts.append(receipt);native_step_times.append(native_times)
  provenance.append({'evidence':str(evidence),'terminal_manifest_sha256':sha(evidence/'terminal_archive_manifest.json'),
   'native_receipt_sha256':sha(evidence/'run.json'),'completed':receipt['completed'],'stop_reason':receipt.get('stop_reason')})
 end=spec['comparison']['window_s'][1];ends=starts[1:]+[end];canonical={};handoffs=[]
 for sensor in spec['comparison']['required_sensors']:
  joined={};previous=None
  for index,(evidence,lo,hi)in enumerate(zip(evidence_paths,starts,ends)):
   values,sources=samples(evidence,sensor)
   require_native_step_coverage(values,native_step_times[index],lo,hi)
   left=closest_time(values,lo);right=closest_time(values,hi)
   require(min(values)<=lo+1e-10 and max(values)>=hi-1e-10,'incomplete mandatory sensor segment')
   if previous is not None:
    old=previous[closest_time(previous,lo)];new=values[left]
    tolerance=max(1e-6,1e-8*max(abs(old),abs(new)))
    require(abs(old-new)<=tolerance,'pressure discontinuity across native checkpoint')
    handoffs.append({'sensor':sensor,'time_s':lo,'parent_p_Pa':old,'continuation_p_Pa':new,'tolerance_Pa':tolerance})
   kept=[(t,p)for t,p in values.items()if lo-1e-10<=t<=hi+1e-10]
   require(kept,'empty sensor segment')
   for t,p in sorted(kept):
    if abs(t-lo)<=1e-10:t=lo
    if abs(t-hi)<=1e-10:t=hi
    # Boundary is shared; keep the authenticated parent sample after consistency check.
    if t not in joined:joined[t]=p
   provenance[index].setdefault('sensor_sources',{})[sensor]={'files':sources,'retained_interval_s':[lo,hi],
    'native_rows':len(values),'canonical_interval_rows':len(kept),'discarded_rows':len(values)-len(kept),
    'native_time_step_coverage_checked':True}
   previous=values
  require(min(joined)==starts[0]and max(joined)==end,'canonical history does not span complete fixed window')
  canonical[sensor]=joined
 return spec,canonical,provenance,handoffs
def evaluate(plan_path,inputs,output,allow_synthetic=False):
 plan=read(plan_path);spec,canonical,provenance,handoffs=verify(plan,inputs,allow_synthetic=allow_synthetic)
 require(not output.exists(),'existing derived evaluation refused')
 output.mkdir(parents=True);package=output/'derived_evaluation_package';package.mkdir()
 shutil.copy2(inputs/'specification.json',package/'specification.json')
 # Preserve the scorer frozen with the source condition, including its grouped wrapper.
 frozen={r['path']:r['sha256']for r in spec['package_code']}
 for name in ['score_reference_supplement.py','score_reference_core_snapshot.py']:
  if name in frozen:
   require(sha(inputs/name)==frozen[name],'frozen scorer changed');shutil.copy2(inputs/name,package/name)
 derived={'kind':'derived_validated_multi_segment_evaluation_not_native_run','case_id':spec['case_id'],
  'completed':True,'health_failure':None,'segments':provenance,'original_native_receipts_unchanged':True,
  'note':'completed refers to the canonical task history; no budget-stopped native attempt is relabelled completed.'}
 if plan.get('synthetic_fixture_only'):derived['kind']='synthetic_chain_verification_not_simulation_result'
 save(package/'run.json',derived)
 case=output/'canonical_case'
 for sensor,values in canonical.items():
  directory=case/'postProcessing'/sensor/'0';directory.mkdir(parents=True)
  (directory/'p').write_text('# Derived canonical history; original native rows retained in segment archives.\n'+''.join(f'{t:.17g} {p:.17g}\n'for t,p in sorted(values.items())))
 loader=importlib.util.spec_from_file_location('frozen_continuation_scorer',package/'score_reference_supplement.py')
 module=importlib.util.module_from_spec(loader);loader.loader.exec_module(module);report=module.analyze(package,case)
 require(report['full_window_all_sensors']and len(report['rows'])==plan['expected_fixed_APE_denominator'],'frozen full-window/denominator check failed')
 report.update(evidence_kind='derived_validated_native_continuation_chain',plan_sha256=sha(plan_path),
  chain_evaluator_sha256=sha(Path(__file__)),segments=provenance,handoff_checks=handoffs,
  original_native_receipts_relabelled=False,model_match_approved=False,Gold_approved=False)
 if plan.get('synthetic_fixture_only'):report['evidence_kind']='synthetic_chain_verification_not_simulation_result'
 save(output/'chain_comparison.json',report)
 with(output/'chain_comparison.csv').open('w',newline='',encoding='utf-8-sig')as stream:
  writer=csv.DictWriter(stream,fieldnames=list(report['rows'][0]));writer.writeheader();writer.writerows(report['rows'])
 shutil.copy2(plan_path,output/'chain_plan.json')
 files=[{'path':p.relative_to(output).as_posix(),'sha256':sha(p)}for p in sorted(output.rglob('*'))if p.is_file()and '__pycache__'not in p.parts]
 save(output/'output_manifest.json',{'files':files,'scope':'derived chain evaluation; native evidence remains in separately hashed original archives'})
 return report
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--plan',type=Path,required=True);p.add_argument('--inputs',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 result=evaluate(a.plan.resolve(),a.inputs.resolve(),a.output.resolve())
 print(json.dumps({'status':result['status'],'per_group_MAPE_percent':result['per_trial_MAPE_percent'],'pooled_MAPE_percent':result['pooled_MAPE_percent']}))
