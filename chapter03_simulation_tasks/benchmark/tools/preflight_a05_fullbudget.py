"""Original-byte A05 pristine deployment and zero-time native solver preflight."""
import datetime,hashlib,json,os,re,shutil,subprocess,tarfile
from pathlib import Path
from validate_cartesian_package import validate
ROOT=Path('/data/chapter3-agent-development/supplement-20261105');TARGET=ROOT/'A05-PETN0344-products-v7-hllc-local1-fullbudget'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 assert os.getuid()==1001 and not TARGET.exists()
 manifest=json.loads(Path('/tmp/pristine_input_manifest.json').read_text());assert sha(Path('/tmp/pristine-inputs.tar.gz'))==manifest['archive_sha256'];TARGET.mkdir()
 with tarfile.open('/tmp/pristine-inputs.tar.gz') as tar:
  for m in tar.getmembers():assert m.isfile() and not Path(m.name).is_absolute() and '..' not in Path(m.name).parts
  tar.extractall(TARGET)
 for r in manifest['files']:assert sha(TARGET/r['path'])==r['sha256']
 for name in ['execution_config.json','run_fullbudget_execution.py','pristine_input_manifest.json']:shutil.copy2('/tmp/'+name,TARGET/name)
 proof={'kind':'A05_pristine_mesh_initial_state_all25_t0_sampling_and_full_native_zero_time_preflight','started_at_UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'passed':False,'physical_integration_started':False,'specification_sha256':sha(TARGET/'specification.json')}
 try:
  result=validate(TARGET);assert result['passed'];proof['native_validation_receipt_sha256']=sha(TARGET/'native_validation/receipt.json')
  case=TARGET/'native_validation/case';control=case/'system/controlDict';original=control.read_text();assert re.search(r'endTime\s+0.05\s*;',original)
  changed,n=re.subn(r'(endTime\s+)[^;]+;',r'\g<1>0;',original);assert n==1;control.write_text(changed)
  p=subprocess.run(['mpirun','-np','4','blastFoam','-parallel'],cwd=case,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=900)
  log=TARGET/'preflight-native-zero.log';log.write_bytes(p.stdout);text=p.stdout.decode(errors='replace')
  proof.update(native_exit_code=p.returncode,native_log_sha256=sha(log),only_preflight_endTime_s=0,source_initialization=json.loads((TARGET/'source_initialization.json').read_text()))
  assert p.returncode==0 and re.search(r'^End\s*$',text,re.M) and not re.search(r'^Time = ',text,re.M) and 'Trying to compile' not in text
  for row in manifest['files']:assert sha(TARGET/row['path'])==row['sha256']
  proof['original_inputs_after_sha256_verified']=True;proof['passed']=True
 finally:
  (TARGET/'preflight.json').write_text(json.dumps(proof,indent=2)+'\n')
 print(json.dumps(proof))
if __name__=='__main__':main()
