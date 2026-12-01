"""Validate a pristine local ERDC package; only a disposable copy uses endTime 0."""
import datetime,hashlib,json,os,re,shutil,subprocess,tarfile
from pathlib import Path
ROOT=Path('/data/chapter3-agent-development/supplement-20261105')
TARGET=ROOT/'ERDC-SL99-5-0p11kg-v3-products-local1-fullbudget2'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def main():
 assert os.getuid()==1001 and not TARGET.exists()
 manifest=json.loads(Path('/tmp/pristine_input_manifest.json').read_text())
 assert sha(Path('/tmp/pristine-inputs.tar.gz'))==manifest['archive_sha256']
 TARGET.mkdir()
 with tarfile.open('/tmp/pristine-inputs.tar.gz') as tar:
  for m in tar.getmembers():assert m.isfile() and not Path(m.name).is_absolute() and '..' not in Path(m.name).parts
  tar.extractall(TARGET)
 for row in manifest['files']:assert sha(TARGET/row['path'])==row['sha256']
 for name in ['run_fullbudget_execution.py','execution_config.json','pristine_input_manifest.json','native_cache_origin.json']:
  shutil.copy2('/tmp/'+name,TARGET/name)
 case=TARGET/'preflight-case';shutil.copytree(TARGET/'case',case)
 origin=json.loads((TARGET/'native_cache_origin.json').read_text())
 assert sha(Path('/tmp/native-cache.tar.gz'))==origin['sha256']
 cache=TARGET/'runtime_cache'
 with tarfile.open('/tmp/native-cache.tar.gz') as tar:tar.extractall(cache)
 for row in origin['files']:assert sha(cache/row['path'])==row['sha256']
 shutil.copytree(cache,case/'dynamicCode')
 proof={'kind':'ERDC_pristine_native_zero_time_preflight','started_at_UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
  'passed':False,'physical_integration_started':False,'specification_sha256':sha(TARGET/'specification.json'),'commands':[]}
 save(TARGET/'preflight.json',proof)
 plans=[['blockMesh'],['/usr/bin/python3',str(TARGET/'initialize_erdc_source.py'),'--package',str(TARGET),'--case',str(case)],['checkMesh'],['decomposePar']]
 for i,argv in enumerate(plans):
  p=subprocess.run(argv,cwd=case,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=900)
  log=TARGET/('preflight-'+str(i)+'.log');log.write_bytes(p.stdout)
  proof['commands'].append({'argv':argv,'exit_code':p.returncode,'log_sha256':sha(log)})
  save(TARGET/'preflight.json',proof);assert p.returncode==0,p.stdout[-3000:]
  if argv==['checkMesh']:assert b'Mesh OK' in p.stdout
 control=case/'system/controlDict';original=control.read_text();assert re.search(r'endTime\s+0.54\s*;',original)
 changed,n=re.subn(r'(endTime\s+)[^;]+;',r'\g<1>0;',original);assert n==1
 control.write_text(changed)
 p=subprocess.run(['mpirun','-np','4','blastFoam','-parallel'],cwd=case,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=900)
 log=TARGET/'preflight-native-zero.log';log.write_bytes(p.stdout);text=p.stdout.decode(errors='replace')
 proof.update(native_exit_code=p.returncode,native_log_sha256=sha(log),only_preflight_endTime_s=0,
  source_initialization=json.loads((TARGET/'source_initialization.json').read_text()))
 proof['passed']=p.returncode==0 and bool(re.search(r'^End\s*$',text,re.M)) and not re.search(r'^Time = ',text,re.M) and 'Trying to compile' not in text
 for row in manifest['files']:assert sha(TARGET/row['path'])==row['sha256']
 proof['original_inputs_after_sha256_verified']=True;save(TARGET/'preflight.json',proof)
 assert proof['passed'],text[-3000:]
 print(json.dumps(proof))
if __name__=='__main__':main()
