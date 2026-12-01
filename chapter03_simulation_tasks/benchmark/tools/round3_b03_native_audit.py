"""Remote read-only calcAlphas call-site and checkout provenance capture."""
from pathlib import Path
import hashlib
import json
import subprocess

base=Path('/data/OpenFOAM/blastfoam')
rows=[]
for p in (base/'src').rglob('*'):
    if p.suffix not in ('.C','.H') or 'lnInclude' in p.parts:continue
    text=p.read_text(errors='replace').splitlines()
    hits=[{'line':i+1,'context':text[max(0,i-3):i+4]} for i,line in enumerate(text) if 'calcAlphas' in line]
    if hits:rows.append({'path':p.relative_to(base).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'hits':hits})
print(json.dumps({'checkout_commit':subprocess.check_output(['git','-C',str(base),'rev-parse','HEAD'],text=True).strip(),
    'source_dirty_status':subprocess.check_output(['git','-C',str(base),'status','--short','--','src'],text=True),
    'kind':'native_source_inspection_no_solver_execution','files':rows},indent=2))
