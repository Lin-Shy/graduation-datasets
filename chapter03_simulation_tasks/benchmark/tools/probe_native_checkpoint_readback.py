"""Independent native postProcess of a positive checkpoint; never integrates time.

All original checkpoint bytes remain in an untouched baseline copy. The working
copy writes native in-memory fields so their constitutive reconstruction can be
compared to the stored conservative state. No solver/library changes or restart
authorization are produced.
"""
import datetime,hashlib,json,math,os,re,shutil,subprocess,tarfile
from pathlib import Path
from continuation_foam_fields_snapshot import read_field

ROOT=Path('/data/chapter3-agent-development/supplement-20261105')
TARGET=ROOT/'A05-checkpoint005-readback-probe-v1-20261106'
LAYOUT={'byte_order':'little','label_bits':32,'scalar_bits':64}
# Fixed before observing readback: roundoff/constitutive continuity tolerances,
# independent of experimental APE/MAPE and unrelated to the 15%/30% bands.
ABSOLUTE={'p':1e-6,'T':1e-8,'rho':1e-10,'rhoE':1e-6,'rhoU':1e-10,'U':1e-10,
          'rho.air':1e-10,'rho.petn':1e-10,'alpha.petn':1e-12}
RELATIVE=1e-8
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def main():
 assert os.getuid()==1001 and not TARGET.exists()
 expected=json.loads(Path('/tmp/export_receipt.json').read_text())
 archive=Path('/tmp/checkpoint.tar.gz');assert sha(archive)==expected['archive_sha256']
 TARGET.mkdir();baseline=TARGET/'baseline';baseline.mkdir()
 with tarfile.open(archive,'r:gz')as tar:
  for item in tar.getmembers():
   assert not item.issym()and not item.islnk()and(baseline/item.name).resolve().is_relative_to(baseline)
  tar.extractall(baseline)
 snapshot=json.loads((baseline/'snapshot.json').read_text())
 for row in snapshot['checkpoint_files']:assert sha(baseline/'case'/row['path'])==row['sha256']
 assert sha(baseline/'specification.json')==snapshot['condition_specification_sha256']
 assert sha(Path('/data/OpenFOAM/blastfoam/bin/blastFoam'))==snapshot['native_solver_binary_sha256']
 assert snapshot['missing_e_native_NO_WRITE']and snapshot['checkpoint_time_s']==.005
 case=TARGET/'working-case';shutil.copytree(baseline/'case',case)
 control=case/'system/controlDict';before=control.read_text();last=before.rfind('}')
 assert last>before.index('functions')and not before[last+1:].strip()
 diagnostic='''\n checkpointNativeReadback {
 type writeObjects; libs ("libutilityFunctionObjects.so");
 objects (e p U T rho rhoE rhoU rho.petn rho.air alpha.petn);
 writeControl timeStep; writeInterval 1;
 }\n'''
 control.write_text(before[:last]+diagnostic+before[last:])
 report={'kind':'positive_checkpoint_native_constitutive_readback_not_time_integration',
  'started_at_UTC':utc(),'passed':False,'checkpoint_time_s':.005,'uid':os.getuid(),
  'source_archive_sha256':expected['archive_sha256'],
  'condition_specification_sha256':snapshot['condition_specification_sha256'],
  'original_solver_binary_sha256':snapshot['native_solver_binary_sha256'],
  'absolute_tolerances':ABSOLUTE,'relative_tolerance':RELATIVE,
  'pressure_APE_MAPE_not_calculated':True,'physical_continuation_dispatched':False,
  'only_probe_dictionary_change':'append native writeObjects diagnostic; original source and production dictionaries untouched',
  'commands':[],'comparisons':[],'control_original_sha256':sha(baseline/'case/system/controlDict'),
  'control_probe_sha256':sha(control)}
 save(TARGET/'readback_receipt.json',report)
 try:
  for name,argv in [('mesh',['mpirun','-np','4','checkMesh','-parallel','-latestTime']),
    ('native-readback',['mpirun','-np','4','blastFoam','-parallel','-postProcess','-latestTime'])]:
   log=TARGET/(name+'.log')
   environment=dict(os.environ)
   if name=='mesh':environment.pop('OMPI_MCA_mca_base_env_list',None)
   with log.open('wb')as f:r=subprocess.run(argv,cwd=case,env=environment,stdout=f,stderr=subprocess.STDOUT,timeout=900)
   item={'argv':argv,'exit_code':r.returncode,'log':log.name,'sha256':sha(log),
    'native_thermo_preload':'original cache injected into solver ranks only'if name!='mesh'else'not needed for checkMesh; solver-only MPI environment entry removed for this utility'}
   report['commands'].append(item);save(TARGET/'readback_receipt.json',report)
   text=log.read_text(errors='replace')
   assert r.returncode==0 and not re.search(r'FOAM FATAL|Trying to compile|\bnan\b',text,re.I),text[-8000:]
   if name=='mesh':assert 'Mesh OK'in text
   else:
    assert 'Calculating Fluxes'not in text and re.search(r'(?m)^End\s*$',text)
    times=[float(t)for t in re.findall(r'(?m)^Time = ([-+\deE.]+)',text)]
    assert times and all(t==.005 for t in times),times
  for rank in range(4):
   a=baseline/'case'/f'processor{rank}/0.005';b=case/f'processor{rank}/0.005'
   assert(b/'e').is_file(),'Native e was not written; no constitutive readback proof'
   derived=read_field(b/'e',binary_layout=LAYOUT)
   report.setdefault('native_reconstructed_e',[]).append({'rank':rank,'sha256':sha(b/'e'),'minimum':min(derived['internal']),'maximum':max(derived['internal']),'count':derived['count']})
   for field,absolute in ABSOLUTE.items():
    old=read_field(a/field,binary_layout=LAYOUT);new=read_field(b/field,binary_layout=LAYOUT)
    assert old['count']==new['count']and old['dimensions']==new['dimensions']and len(old['internal'])==len(new['internal'])
    maximum=0.;bad=0;largest_scaled=0.
    for x,y in zip(old['internal'],new['internal']):
     error=abs(x-y);tolerance=absolute+RELATIVE*max(abs(x),abs(y));maximum=max(maximum,error);largest_scaled=max(largest_scaled,error/tolerance)
     if error>tolerance:bad+=1
    if field in ['p','T','rho','rho.air','rho.petn']:assert min(new['internal'])>0
    row={'rank':rank,'field':field,'components_compared':len(old['internal']),'absolute_tolerance':absolute,'relative_tolerance':RELATIVE,'max_absolute_difference':maximum,'max_error_to_tolerance_ratio':largest_scaled,'failed_components':bad,'original_field_sha256':sha(a/field),'native_readback_field_sha256':sha(b/field)}
    report['comparisons'].append(row)
    save(TARGET/'readback_receipt.json',report)
    assert bad==0,('Native checkpoint reconstruction changed state',row)
  for row in snapshot['checkpoint_files']:assert sha(baseline/'case'/row['path'])==row['sha256']
  assert all({float(p.name)for p in(case/f'processor{i}').iterdir()if p.is_dir()and re.fullmatch(r'[-+\deE.]+',p.name)}=={.005}for i in range(4))
  report.update(passed=True,all_baseline_bytes_unchanged=True,
   internal_state_fields_verified=['p','T','U','rho','rhoE','rhoU','rho.air','rho.petn','alpha.petn'],
   boundary_state_scope='Required native pressure probes written; compare them separately to original checkpoint-time samples. Internal field proof does not claim all patch values identical.',
   original_live_parent_operated=False)
 except BaseException as error:
  report['failure']=str(error);raise
 finally:
  report['finished_at_UTC']=utc();save(TARGET/'readback_receipt.json',report)
 print(json.dumps({'passed':report['passed'],'receipt_path':str(TARGET/'readback_receipt.json'),'receipt_sha256':sha(TARGET/'readback_receipt.json')}))
if __name__=='__main__':main()
