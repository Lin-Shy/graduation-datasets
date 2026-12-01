"""One-factor spatial limiter diagnostic; unchanged charge, mesh and3ms target."""
from pathlib import Path
import hashlib
import json
import shutil
import sys
import tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
source=ROOT/'references/construction/20261022-fixed-b10';target=ROOT/'references/construction/20261022-b10-stability'
if target.exists():raise SystemExit('existing_stability_input_refused')
target.mkdir();name='B10-1-minmod';shutil.copytree(source/'B10-1',target/name)
record=load(source/'B10-1-build.json');record['original_physical_input_identity_sha256']=record['input_identity_sha256']
p=target/name/'system/fvSchemes';text=p.read_text()
if text.count('vanAlbada')!=7 or text.count('vanAlbadaV')!=1:raise ValueError('unexpected_spatial_limiter')
p.write_text(text.replace('vanAlbadaV','MinmodV').replace('vanAlbada','Minmod'))
record['numerical_stability_diagnostic']={'changed':'vanAlbada/vanAlbadaV reconstruction to Minmod/MinmodV only',
    'unchanged':['mesh','geometry','charge volume/density/EOS/initiation','initial/boundary fields','maxCo0.5','maxDeltaT1us','target3ms','gauges'],
    'basis':'Original B10-1 has extreme low-density-cell temperature and shrinking CFL time step. More restrictive slope limiting is a diagnostic, not approved pressure accuracy or a substituted task Gold.',
    'native_implementation':'OpenFOAM9 Minmod.H: max(min(r,1),0); Minmod.C registers scalar and vector variants',
    'source_files':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)} for p in sorted((ROOT/'references/construction/limiter-source').glob('Minmod.*'))]}
record['input_files']=[{'path':p.relative_to(target/name).as_posix(),'sha256':sha256(p)} for p in sorted((target/name).rglob('*')) if p.is_file()]
original={r['path']:r['sha256'] for r in load(source/'B10-1-build.json')['input_files']}
if [r['path'] for r in record['input_files'] if r['sha256']!=original[r['path']]]!=['system/fvSchemes']:raise ValueError('unexpected_physical_input_change')
record['input_identity_sha256']=hashlib.sha256(json.dumps(record['input_files'],sort_keys=True).encode()).hexdigest()
record['condition_id']=name+'-'+record['input_identity_sha256'][:16]
dump(target/(name+'-build.json'),record);shutil.copyfile(ROOT/'tools/run_reference.py',target/'run_reference.py')
with tarfile.open(target.parent/'20261022-b10-stability-input.tar.gz','w:gz') as archive:
    for p in target.iterdir():archive.add(p,arcname=p.name)
print('prepared one-factor limiter diagnostic; target remains',record['end_time_s'])
