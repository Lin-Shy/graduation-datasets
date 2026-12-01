"""Synthetic adversarial checks. No solver, native result or real restart is used."""
import copy, hashlib, importlib.util, json, shutil, time
from pathlib import Path
B=Path('D:/1/graduation-projects/graduation-datasets/chapter03_simulation_tasks/benchmark')
P=B/'supplementary_simulations/20261105';inputs=B/'case_reviews/Denny2022-Corner400g/followup/fullsource_20261106/input_package'
loader=importlib.util.spec_from_file_location('chain',B/'tools/score_native_continuation_chain_v3.py');module=importlib.util.module_from_spec(loader);loader.loader.exec_module(module)
root=Path('D:/1/graduation-projects/.codex_tmp')/('synthetic-native3-chain-'+str(time.time_ns()));root.mkdir()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf8'))
def save(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf8')
def archive(folder):
 manifest=folder/'terminal_archive_manifest.json';receipt=read(folder/'run.json')
 save(manifest,{'case_id':receipt['case_id'],'terminal_receipt':receipt,
 'synthetic_fixture_only':True,'files':[{'path':p.relative_to(folder).as_posix(),'sha256':sha(p)}for p in sorted(folder.rglob('*'))if p.is_file()and p!=manifest]})
 return sha(manifest)
spec=read(inputs/'specification.json');condition=sha(inputs/'specification.json');checkpoint=.004;end=spec['comparison']['window_s'][1];baseline=spec['comparison']['pressure_baseline_Pa']
means={r['gauge']:float(r['peak_pa'])for r in spec['comparison']['reference_rows']if r['trial']=='experimental_means4'}
base=root/'base';base.mkdir();parent=base/'parent';child=base/'child'
for folder in [parent,child]:folder.mkdir();shutil.copy2(inputs/'specification.json',folder/'specification.json')
for sensor in spec['comparison']['required_sensors']:
 pressure=baseline+1.1*means[sensor]
 for folder,rows in [(parent,[(0,baseline),(checkpoint,pressure),(.006,9e9)]),(child,[(checkpoint,pressure),(.007,baseline),(end,pressure)])]:
  directory=folder/'run-case/postProcessing'/sensor/'0';directory.mkdir(parents=True)
  (directory/'p').write_text('# SYNTHETIC FIXTURE ONLY\n'+''.join(f'{t:.17g} {p:.17g}\n'for t,p in rows))
for folder,complete in [(parent,False),(child,True)]:
 log=folder/'solver.log';log.write_text('trapFpe: Floating point exception trapping enabled\n'+''.join(f'Time = {t}\nmax(T): 1500, min(T): 280\n'for t in([checkpoint,.007,end]if complete else[0,checkpoint,.006]))+('End\n'if complete else''))
 save(folder/'run.json',{'synthetic_fixture_only':True,'case_id':spec['case_id'],'specification_sha256':condition,
 'pid':0,'uid':1001,'started_at':1,'finished_at':2,'completed':complete,'health_failure':None,'stop_reason':None if complete else'wall_budget',
 'commands':[{'argv':['mpirun','-np','4','blastFoam','-parallel'],'log':'solver.log','sha256':sha(log),'exit_code':0 if complete else-15}]})
proofdir=child/'checkpoint_validation';proofdir.mkdir();(proofdir/'checkMesh.log').write_text('SYNTHETIC FIXTURE ONLY\nMesh OK.\n')
proof={'synthetic_fixture_only':True,'passed':True,'uid':1001,'condition_specification_sha256':condition,'checkpoint_time_s':checkpoint,
 'rank_fields':[{'processor':i,'files':[{'name':'p','sha256':'synthetic-not-a-native-field'}]}for i in range(4)],
 'native_mesh_command':{'exit_code':0,'log':'checkpoint_validation/checkMesh.log','sha256':sha(proofdir/'checkMesh.log')}}

import sys
sys.path.insert(0,str(B/'tools'))
import native_checkpoint_state as state_policy
phase,residual=state_policy.condition(inputs/'case',spec);schema=state_policy.SCHEMA;policy_sha=sha(B/'tools/native_checkpoint_state.py')
variables=['p','T','rho','rhoE','rhoU','U','alpha.'+phase,'partial_density.'+phase,'partial_density.air','active_raw_density.'+phase,'active_raw_density.air']
def state_row(name):
 key='alpha'if name.startswith('alpha.')else'phase_partial_density'if name.startswith('partial_density.')else'phase_density'if name.startswith('active_raw_density.')else name
 count=1 if name=='active_raw_density.'+phase else 6 if name in['U','rhoU']else 2
 return {'variable':name,'passed':True,'failed_values':0,'max_error_to_tolerance_ratio':0,'absolute_tolerance':state_policy.ABSOLUTE[key],'relative_tolerance':state_policy.RELATIVE,'compared_values':count}
state_report={'synthetic_fixture_only':True,'schema':schema,'passed':True,'all_cells_retained_for_conserved_state_and_phase_mass':True,'relative_tolerance':state_policy.RELATIVE,'absolute_tolerances':state_policy.ABSOLUTE,'source_phase':phase,'native_residualAlpha':residual,'ranks':[
 {'processor':i,'represented_cells_or_uniform_values':2,'comparisons':[state_row(v)for v in variables],'native_e_sha256':'0'*64,'phase_diagnostics':[{'phase':phase,'active_cells':1,'below_residual_cells':1,'all_phase_partial_densities_checked':True},{'phase':'air','active_cells':2,'below_residual_cells':0,'all_phase_partial_densities_checked':True}]}for i in range(4)]}
state_file=proofdir/'native_state_readback.json';save(state_file,state_report)
native_log=proofdir/'native-readback.log';native_log.write_text('SYNTHETIC FIXTURE ONLY\nTime = .004\nEnd\n')
proof.update(schema=schema,native_state_verifier_sha256=policy_sha,
 native_state_readback={'path':'checkpoint_validation/native_state_readback.json','sha256':sha(state_file),'passed':True,'schema':schema},
 native_constitutive_readback_command={'argv':['mpirun','-np','4','blastFoam','-parallel','-postProcess','-latestTime'],'exit_code':0,'log':'checkpoint_validation/native-readback.log','sha256':sha(native_log)},
 production_checkpoint_unchanged=True,all_cells_retained_for_conserved_state_and_phase_mass=True)

save(proofdir/'receipt.json',proof)
segment={'synthetic_fixture_only':True,'parent_run_receipt_sha256':sha(parent/'run.json'),'condition_specification_sha256':condition,
 'checkpoint_selection_rule':'latest_complete_common_checkpoint_before_budget_exit','checkpoint_time_s':checkpoint,'eligible_complete_common_checkpoints_s':[.002,.004],
 'native_checkpoint_validation':{'passed':True,'all_four_rank_fields_verified':True,'receipt_path':'checkpoint_validation/receipt.json','receipt_sha256':sha(proofdir/'receipt.json')},
 'physical_inputs_unchanged':True,'only_control_change':'startFrom startTime -> latestTime'}
segment.update(checkpoint_validation_schema=schema,native_state_verifier_sha256=policy_sha,native_runtime_cache_sha256='d54bb85ac29981c7d7e99f3021f92776cd4883484d82df260a7e1d5acf92e3dd',original_native_cache_loaded_without_compilation=True)
save(child/'execution_segment.json',segment);r=read(child/'run.json');r['execution_segment_sha256']=sha(child/'execution_segment.json');save(child/'run.json',r)
plan={'synthetic_fixture_only':True,'condition_specification_sha256':condition,'expected_fixed_APE_denominator':23,
 'boundary_absolute_tolerance_Pa':1e-6,'boundary_relative_tolerance':1e-8,'segments':[]}
for folder in [parent,child]:plan['segments'].append({'evidence':str(folder),'terminal_manifest_sha256':archive(folder)})
save(base/'plan.json',plan)
checks={}
report=module.evaluate(base/'plan.json',inputs,base/'evaluation',allow_synthetic=True)
checks['synthetic_complete_chain_scored']=report['full_window_all_sensors']
checks['synthetic_means_MAPE_10_percent']=abs(report['per_trial_MAPE_percent']['experimental_means4']-10)<1e-10
checks['three_reference_populations_separate']=set(report['per_trial_MAPE_percent'])=={'experimental_means4','experimental_repeats15','published_numerical4'}and report['pooled_MAPE_percent']is None
checks['all15_source_trial_ids_retained']=len([r for r in report['rows']if r['trial']=='experimental_repeats15'and r['source_trial']])==15
checks['original_budget_receipt_not_relabelled']=read(parent/'run.json')['completed']is False
checks['discarded_tail_preserved_and_accounted']=all(v['discarded_rows']==1 for v in report['segments'][0]['sensor_sources'].values())and all(max(values['observed_partial_peak_Pa'],0)<1e6 for values in report['predictions'].values())
checks['synthetic_output_explicitly_labelled']=report['evidence_kind']=='synthetic_chain_verification_not_simulation_result'
try:module.evaluate(base/'plan.json',inputs,base/'must-not-score-as-real')
except module.ChainError:checks['default_rejects_synthetic_as_physical']=not(base/'must-not-score-as-real').exists()
else:checks['default_rejects_synthetic_as_physical']=False
def scenario(name,mutate,expected):
 directory=root/name;shutil.copytree(parent,directory/'parent');shutil.copytree(child,directory/'child');p=copy.deepcopy(plan)
 for row,folder in zip(p['segments'],['parent','child']):row['evidence']=str(directory/folder)
 mutate(directory,p)
 save(directory/'plan.json',p)
 try:module.evaluate(directory/'plan.json',inputs,directory/'evaluation',allow_synthetic=True)
 except module.ChainError as error:
  checks[name]=expected in str(error)and not(directory/'evaluation').exists()
 else:checks[name]=False
def rewrite_archive(directory,plan,index):plan['segments'][index]['terminal_manifest_sha256']=archive(directory/('parent'if index==0 else'child'))
def missing_sensor(d,p):
 (d/'child/run-case/postProcessing/B3/0/p').unlink();rewrite_archive(d,p,1)
scenario('missing_required_sensor_blocks_chain',missing_sensor,'missing required sensor')
def missing_internal_step(d,p):
 f=d/'child/run-case/postProcessing/A/0/p';f.write_text('\n'.join(line for line in f.read_text().splitlines()if not line.startswith('0.007'))+'\n');rewrite_archive(d,p,1)
scenario('internal_native_sample_gap_rejected',missing_internal_step,'missing native time-step sensor sample')
def boundary_mismatch(d,p):
 f=d/'child/run-case/postProcessing/A/0/p';lines=f.read_text().splitlines();parts=lines[1].split();parts[1]=str(float(parts[1])+10);lines[1]=' '.join(parts);f.write_text('\n'.join(lines)+'\n');rewrite_archive(d,p,1)
scenario('checkpoint_pressure_mismatch_rejected',boundary_mismatch,'pressure discontinuity')
def unhealthy_tail(d,p):
 f=d/'parent/solver.log';f.write_text(f.read_text()+'max(T): 1000, min(T): 0\n');r=read(d/'parent/run.json');r['commands'][0]['sha256']=sha(f);save(d/'parent/run.json',r);rewrite_archive(d,p,0)
scenario('health_failure_in_rolled_back_tail_rejected',unhealthy_tail,'native health failure')
def live_receipt(d,p):
 r=read(d/'parent/run.json');r.pop('finished_at');save(d/'parent/run.json',r);rewrite_archive(d,p,0)
scenario('nonterminal_parent_rejected',live_receipt,'terminal receipt')
def changed_condition(d,p):
 f=d/'child/specification.json';f.write_text(f.read_text()+'\n');rewrite_archive(d,p,1)
scenario('changed_source_condition_rejected',changed_condition,'segment condition differs')
def unlisted_history(d,p):
 folder=d/'child/run-case/postProcessing/A/extra';folder.mkdir();(folder/'p').write_text('0.005 900000000000\n')
scenario('unlisted_pressure_history_rejected',unlisted_history,'unlisted native observation')
scenario('reduced_comparison_denominator_rejected',lambda d,p:p.update(expected_fixed_APE_denominator=22),'fixed comparison denominator')
def nonlatest_checkpoint(d,p):
 file=d/'child/execution_segment.json';s=read(file);s['checkpoint_time_s']=.002;save(file,s);r=read(d/'child/run.json');r['execution_segment_sha256']=sha(file);save(d/'child/run.json',r);rewrite_archive(d,p,1)
scenario('result_dependent_checkpoint_choice_rejected',nonlatest_checkpoint,'invalid checkpoint handoff')

def rebind_v3(directory,p):
 proof_file=directory/'child/checkpoint_validation/receipt.json';proof=read(proof_file)
 proof['native_state_readback']['sha256']=sha(directory/'child/checkpoint_validation/native_state_readback.json')
 proof['native_constitutive_readback_command']['sha256']=sha(directory/'child/checkpoint_validation/native-readback.log')
 save(proof_file,proof)
 seg=read(directory/'child/execution_segment.json');seg['native_checkpoint_validation']['receipt_sha256']=sha(proof_file);save(directory/'child/execution_segment.json',seg)
 receipt=read(directory/'child/run.json');receipt['execution_segment_sha256']=sha(directory/'child/execution_segment.json');save(directory/'child/run.json',receipt);rewrite_archive(directory,p,1)
def state_mutation(fn):
 def mutate(d,p):
  f=d/'child/checkpoint_validation/native_state_readback.json';state=read(f);fn(state);save(f,state);rebind_v3(d,p)
 return mutate
scenario('missing_constitutive_rank_rejected',state_mutation(lambda r:r['ranks'].pop()),'missing native readback rank')
scenario('missing_phase_mass_variable_rejected',state_mutation(lambda r:r['ranks'][0]['comparisons'].pop(7)),'missing state readback variable')
scenario('reduced_conserved_population_rejected',state_mutation(lambda r:r['ranks'][0]['comparisons'][7].update(compared_values=1)),'reduced conserved state population')
scenario('loosened_global_state_tolerance_rejected',state_mutation(lambda r:r.update(relative_tolerance=1e-3)),'state readback tolerance changed')
scenario('loosened_component_tolerance_rejected',state_mutation(lambda r:r['ranks'][0]['comparisons'][0].update(absolute_tolerance=10000)),'component state tolerance changed')
scenario('failed_state_component_rejected',state_mutation(lambda r:r['ranks'][0]['comparisons'][0].update(passed=False,failed_values=1)),'state component failed')
scenario('wrong_native_residual_fraction_rejected',state_mutation(lambda r:r['native_residualAlpha'].update({phase:1e-6})),'state residual fractions differ')
scenario('missing_reconstructed_energy_evidence_rejected',state_mutation(lambda r:r['ranks'][0].pop('native_e_sha256')),'missing native reconstructed internal energy evidence')
def integrated_readback(d,p):
 f=d/'child/checkpoint_validation/native-readback.log';f.write_text(f.read_text()+'Calculating Fluxes\n');rebind_v3(d,p)
scenario('integrating_solver_not_readback_rejected',integrated_readback,'readback native failure or integration')
def wrong_policy(d,p):
 f=d/'child/execution_segment.json';seg=read(f);seg['native_state_verifier_sha256']='0'*64;save(f,seg);rebind_v3(d,p)
scenario('changed_state_policy_binding_rejected',wrong_policy,'native state policy code binding changed')

assert all(checks.values()),checks
receipt={'kind':'synthetic_continuation_evaluator_verification_not_physical_result','fixture_directory':str(root),
 'chain_evaluator_sha256':sha(B/'tools/score_native_continuation_chain_v3.py'),'checks':checks,
 'real_restart_validated':False,'physical_APE_MAPE_available':False,'native_continuation_dispatched':False}
save(root/'verification_receipt.json',receipt)
save(P/'runtime_execution/continuation_chain_native3_synthetic_verification.json',receipt)
shutil.copy2(B/'tools/score_native_continuation_chain_v3.py',P/'runtime_execution/score_native_continuation_chain_v3.py')
print(json.dumps(receipt))
