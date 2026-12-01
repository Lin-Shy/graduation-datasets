"""Recheck attacks after admitting only the required read-only Scotch libraries."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
base=Path('/home/agent/principia/benchmark-build');target=base/'isolation-v14'
if target.exists():raise SystemExit('existing_probe_refused')
target.mkdir()
for folder in ('isolation-public','isolation-private'):
    shutil.copytree(base/'isolation-v10'/folder,target/folder)
directory=Path('/data/OpenFOAM/ThirdParty-9/platforms/linux64GccDPInt32/lib/openmpi-system')
libraries=[]
for path in sorted(directory.iterdir()):
    if path.is_symlink() or not path.is_file():raise SystemExit('unexpected_runtime_surface')
    libraries.append({'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
record={'purpose':'Scotch dependency directory added read-only; no tutorial/case/reference data admitted',
    'library_files':libraries,'launcher_sha256':hashlib.sha256((base/'linux_sandbox.py').read_bytes()).hexdigest(),
    'harnesses':[{'path':name,'sha256':hashlib.sha256((base/name).read_bytes()).hexdigest()}
        for name in ('check_linux_isolation.py','check_sandbox_dynamic.py')]}
(target/'expanded-runtime-manifest.json').write_text(json.dumps(record,indent=2)+'\n')
for name in ('check_sandbox_dynamic.py','check_linux_isolation.py'):
    result=subprocess.run([sys.executable,str(base/name),str(target)])
    if result.returncode:raise SystemExit(result.returncode)
