"""Validate a new immutable Cartesian package without starting physical integration."""
import argparse,hashlib,importlib.util,json,os,shutil,subprocess,sys,time
from pathlib import Path
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def validate(package):
 assert os.name=='posix' and os.getuid()!=0
 spec=json.loads((package/'specification.json').read_text())
 for group,base in [('input_files',package/'case'),('package_code',package),('source_files',package)]:
  for row in spec[group]:assert digest(base/row['path'])==row['sha256'],row['path']
 out=package/'native_validation';assert not out.exists(),'Existing validation attempt refused';out.mkdir()
 case=out/'case';shutil.copytree(package/'case',case)
 receipt={'case_id':spec['case_id'],'kind':'native_mesh_and_initial_state_validation_only_no_physical_solver',
  'pid':os.getpid(),'uid':os.getuid(),'started_at':time.time(),'specification_sha256':digest(package/'specification.json'),
  'validator_code_sha256':digest(Path(__file__)),'commands':[],'passed':False,'solver_started':False}
 save(out/'receipt.json',receipt)
 plans=[['blockMesh'],['setFields'],['postProcess','-func','writeCellVolumes','-time','0'],
  [sys.executable,str(package/'initialize_cartesian_products.py'),'--package',str(package),'--case',str(case)],
  ['checkMesh'],['decomposePar'],['postProcess','-fields','(p)','-time','0']]
 try:
  for i,argv in enumerate(plans):
   log=out/f'{i}-{Path(argv[0]).name}.log';row={'argv':argv,'started_at':time.time(),'log':log.name};receipt['commands'].append(row)
   with log.open('wb')as f:result=subprocess.run(argv,cwd=case,stdout=f,stderr=subprocess.STDOUT,timeout=900)
   row.update(exit_code=result.returncode,finished_at=time.time(),sha256=digest(log));save(out/'receipt.json',receipt)
   assert result.returncode==0,f'{argv[0]} failed'
   if argv==['checkMesh']:assert 'Mesh OK' in log.read_text(errors='replace')
  shutil.copy2(package/'source_initialization.json',out/'source_initialization.json')
  loader=importlib.util.spec_from_file_location('validation_fixed_scorer',package/'score_reference_supplement.py')
  scorer=importlib.util.module_from_spec(loader);loader.loader.exec_module(scorer)
  sampling=scorer.analyze(package,case)
  assert all(r['sample_count']>=1 and not r['errors'] and r['last_time_s']==0 for r in sampling['predictions'].values())
  assert not sampling['full_window_all_sensors'] and all(r['APE_percent'] is None for r in sampling['rows'])
  save(out/'initial_sampling_check.json',{'kind':'native_t0_only_no_physical_integration','required_sensors':sampling['required_sensors'],'predictions':sampling['predictions'],'APE_MAPE_available':False})
  receipt['passed']=True
 finally:
  receipt['finished_at']=time.time();save(out/'receipt.json',receipt)
 return receipt
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);args=p.parse_args();validate(args.package.resolve())
