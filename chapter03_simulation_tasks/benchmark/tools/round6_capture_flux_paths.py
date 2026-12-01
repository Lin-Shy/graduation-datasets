"""Capture original upstream energy/activation execution paths without editing them."""
from pathlib import Path
import json,shlex,subprocess,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,sha256
out=ROOT/'references/review/round6/native-flux-paths';out.mkdir(exist_ok=False)
code=r'''from pathlib import Path
import hashlib,json,tarfile
from datetime import datetime,timezone
base=Path('/data/OpenFOAM/blastfoam');out=Path('/home/agent/principia/benchmark-build/diagnostic-20261027-flux-paths');out.mkdir(exist_ok=False)
names={'compressibleBlastSystem.C','compressibleBlastSystem.H','timeIntegrationSystem.C','timeIntegrationSystem.H','timeIntegrationSystemTemplates.C','activationModel.C','activationModel.H','linearActivation.C','SSPRK2.C','SSPRK3.C','detonatingFluidBlastThermo.C','detonatingFluidBlastThermoI.H'}
rows=[]
for p in sorted((base/'src').rglob('*')):
 if p.suffix in ('.C','.H') and any(w in p.name.lower() for w in ('riemann','kurganov')) and p.is_file():
  rel=p.relative_to(base);dest=out/rel;dest.parent.mkdir(parents=True,exist_ok=True);raw=p.read_bytes();dest.write_bytes(raw)
  rows.append({'upstream_path':str(p),'capture_path':rel.as_posix(),'sha256':hashlib.sha256(raw).hexdigest()})
(out/'capture.json').write_text(json.dumps({'utc':datetime.now(timezone.utc).isoformat(),'files':rows,'upstream_modified':False},indent=2)+'\n')
with tarfile.open(out/'capture.tar.gz','w:gz') as tar:
 for name in ('src','capture.json'):tar.add(out/name,arcname=name)
print(str(out/'capture.tar.gz'))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',code])],check=True,capture_output=True,text=True)
subprocess.run(['scp','-q','yan_yun_agent:'+r.stdout.strip(),str(out/'capture.tar.gz')],check=True)
with tarfile.open(out/'capture.tar.gz') as tar:
    for m in tar.getmembers():
        if Path(m.name).is_absolute() or '..' in Path(m.name).parts or not(m.isfile() or m.isdir()):raise ValueError('unsafe_capture')
    tar.extractall(out,filter='data')
print('captured',len(json.loads((out/'capture.json').read_text())['files']),'source paths')
