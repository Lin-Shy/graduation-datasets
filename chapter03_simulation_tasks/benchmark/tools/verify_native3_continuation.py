"""Synthetic safety/coverage checks; no physical result or native pass fabricated."""
import copy,hashlib,json,sys,tempfile
from pathlib import Path
import native_checkpoint_state as state
import budget_continuation_native_v3 as executor
from continuation_foam_fields_snapshot import read_field

def verify(output):
 output.mkdir(parents=True,exist_ok=False);baseline=output/'synthetic_baseline';new=output/'synthetic_readback'
 phase='petn';spec={'source_phase':phase};checks={}
 initial={'p':[100000.,100000.],'T':[300.,300.],'rho':[500.5,1.],
  'rhoE':[1e8,1e8],'rhoU':[(0.,0.,0.),(0.,0.,0.)],'U':[(0.,0.,0.),(0.,0.,0.)],
  'alpha.petn':[.5,5e-11],'rho.petn':[1000.,1.],'rho.air':[1.,1.],'e':[200000.,1e8]}
 def write(root,rank,name,values):
  d=root/f'processor{rank}/0.005';d.mkdir(parents=True,exist_ok=True)
  base='alpha'if name.startswith('alpha.')else'rho'if name.startswith('rho.')else name
  vector=name in['U','rhoU'];kind='vector'if vector else'scalar';cls='volVectorField'if vector else'volScalarField'
  dims=' '.join(map(str,state.DIMENSIONS[base]));body='\n'.join('('+ ' '.join(map(str,x))+')'if vector else str(x)for x in values)
  (d/name).write_text('/* SYNTHETIC IO FIXTURE: NOT A SIMULATION OR NATIVE VALIDATION */\nFoamFile { format ascii; class '+cls+'; object '+name+'; }\ndimensions ['+dims+'];\ninternalField nonuniform List<'+kind+'> '+str(len(values))+'\n(\n'+body+'\n);\nboundaryField {}\n')
 for root in [baseline,new]:
  (root/'constant').mkdir(parents=True);(root/'constant/phaseProperties').write_text('phases (petn air);\npetn { residualAlpha 1e-10; }\nair { residualAlpha 1e-10; }\n')
  for rank in range(4):
   for name,values in initial.items():
    if root==baseline and name=='e':continue
    write(root,rank,name,values)
   clock=root/f'processor{rank}/0.005/uniform/time';clock.parent.mkdir();clock.write_text('value .005; deltaT 1e-6; index 5000;\n')
 # A tiny absent-phase primitive-density change is reported. All partial mass
 # values remain tested using the original density-unit absolute tolerance.
 write(new,0,'rho.petn',[1000.,.5]);write(new,0,'rho',[500.5,1.-2.5e-11])
 before=state.inspect(baseline,spec,.005,read_field);result=state.compare(baseline,new,spec,.005,read_field)
 checks['native_NO_WRITE_e_supported_with_all_conservative_fields']=all(not r['native_e_stored']for r in before)
 checks['all_four_ranks_and_conserved_cell_populations_checked']=result['passed']and len(result['ranks'])==4 and all(r['compared_values']==2 for rank in result['ranks']for r in rank['comparisons']if r['variable'].startswith('partial_density.'))
 checks['absent_phase_raw_change_remains_visible']=result['ranks'][0]['phase_diagnostics'][0]['below_residual_max_raw_density_difference']==.5
 def reject(name,root,rank,field,values,inspect_only=False):
  file=root/f'processor{rank}/0.005'/field;old=file.read_bytes()if file.exists()else None
  try:
   if values is None:file.unlink()
   else:write(root,rank,field,values)
   try:
    r=state.inspect(root,spec,.005,read_field)if inspect_only else state.compare(baseline,new,spec,.005,read_field)
    checks[name]=not inspect_only and r['passed']is False
   except(state.StateError,ValueError):checks[name]=True
  finally:
   if old is not None:file.write_bytes(old)
 reject('missing_stored_conservative_energy_rejected',baseline,1,'rhoE',None,True)
 reject('missing_native_reconstructed_internal_energy_rejected',new,1,'e',None)
 reject('inactive_phase_large_partial_mass_change_rejected',new,0,'rho.petn',[1000.,1e8])
 reject('active_phase_density_change_rejected',new,0,'rho.petn',[1001.,.5])
 reject('total_energy_change_rejected',new,0,'rhoE',[1e8+100.,1e8])
 reject('momentum_change_rejected',new,0,'rhoU',[(0.,0.,0.),(1e-5,0.,0.)])
 reject('pressure_change_rejected',new,0,'p',[100000.01,100000.])
 reject('zero_temperature_rejected',new,0,'T',[0.,300.])
 reject('nonfinite_pressure_rejected',new,0,'p',[float('nan'),100000.])
 reject('wrong_volume_fraction_rejected',new,0,'alpha.petn',[1.1,5e-11])
 # Nonfinite checkpoint state is physical failure, not an incomplete checkpoint
 # that may be silently skipped in favor of an earlier time directory.
 bad=baseline/'processor0/0.005/p';old=bad.read_bytes();write(baseline,0,'p',[float('nan'),100000.])
 try:
  try:executor.inspect_checkpoint(baseline,spec,.005,read_field)
  except executor.PhysicalStateError:checks['nonfinite_checkpoint_aborts_assessment_not_earlier_selection']=True
  else:checks['nonfinite_checkpoint_aborts_assessment_not_earlier_selection']=False
 finally:bad.write_bytes(old)
 clock=baseline/'processor2/0.005/uniform/time';old=clock.read_bytes();clock.write_text('value .009; deltaT 1e-6;')
 try:
  try:state.inspect(baseline,spec,.005,read_field)
  except state.StateError:checks['inconsistent_native_clock_rejected']=True
  else:checks['inconsistent_native_clock_rejected']=False
 finally:clock.write_bytes(old)
 checks['all_baseline_bytes_unchanged']=state.inspect(baseline,spec,.005,read_field)==before
 original_props=executor.props;executor.props=lambda _: {'ActiveState':'active','MainPID':'1'}
 try:
  try:executor.parent_terminal(output/'nonexistent_live_parent','ch3-synthetic-live.service')
  except executor.GuardError as error:checks['live_parent_refused_before_checkpoint_or_copy']='still live'in str(error)
  else:checks['live_parent_refused_before_checkpoint_or_copy']=False
 finally:executor.props=original_props
 assert all(checks.values()),checks
 report={'kind':'synthetic_native3_state_and_guard_checks_not_native_or_accuracy_results','passed':True,'checks':checks,
  'helper_sha256':state.sha(Path(state.__file__)),'executor_sha256':state.sha(Path(executor.__file__)),
  'new_physical_simulation':False,'native_checkpoint_restart_validated':False,'physical_APE_MAPE':None}
 (output/'verification.json').write_text(json.dumps(report,indent=2)+'\n');return report
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(verify(a.output.resolve())))
