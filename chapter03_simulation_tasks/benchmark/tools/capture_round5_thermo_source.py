"""Capture exact native model equations, without changing source or binaries."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,shlex,subprocess,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,sha256
out=ROOT/'references/review/round5/native-model-equations';out.mkdir(exist_ok=True)
code='''from pathlib import Path
import hashlib,json,subprocess
base=Path('/data/OpenFOAM/blastfoam');rows=[]
names={'JWLI.H','JWL.C','JWL.H','eConstBlastThermoI.H','eConstBlastThermo.C',
 'detonatingFluidBlastThermo.C','linearActivation.C','activationModel.C','twoPhaseFluidBlastThermo.H'}
for p in (base/'src').rglob('*'):
 if not p.is_file() or p.is_symlink() or 'lnInclude' in p.parts or p.name not in names:continue
 raw=p.read_bytes();rows.append({'remote_path':str(p),'name':p.name,'sha256':hashlib.sha256(raw).hexdigest(),'text':raw.decode()})
git={'head':subprocess.check_output(['git','-C',str(base),'rev-parse','HEAD'],text=True).strip(),
 'src_status':subprocess.check_output(['git','-C',str(base),'status','--porcelain','--','src'],text=True)}
print(json.dumps({'files':rows,'git':git}))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',code])],capture_output=True,text=True,check=True)
value=json.loads(r.stdout);rows=[]
for f in value['files']:
    p=out/f['name'];raw=f.pop('text').encode()
    if hashlib.sha256(raw).hexdigest()!=f['sha256']:raise ValueError('source_transport_hash')
    if p.exists() and sha256(p)!=f['sha256']:raise ValueError('existing_source_capture_changed')
    p.write_bytes(raw);rows.append({**f,'path':p.relative_to(ROOT).as_posix()})
dump(out/'capture.json',{'captured_utc':datetime.now(timezone.utc).isoformat(),'files':rows,'git':value['git'],
    'scope':'Read-only native source capture. Source equations do not establish which runtime branches executed or the amount of energy correction.'})
print('captured',len(rows),'native model sources; src status',repr(value['git']['src_status']))
