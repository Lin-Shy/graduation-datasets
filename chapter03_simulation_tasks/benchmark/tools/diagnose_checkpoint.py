"""Read-only actual checkpoint diagnostics; never interpret a partial run as Gold."""
from datetime import datetime,timezone
from pathlib import Path
import argparse
import hashlib
import json
import sys
base=Path('/home/agent/principia/benchmark-build')
sys.path.insert(0,str(base/'component-controls-v5'))
from evaluator.foam_fields import read_field
from evaluator.foam_mesh import read_mesh
p=argparse.ArgumentParser();p.add_argument('--case',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
if a.output.exists():raise SystemExit('existing_diagnostic_refused')
layout={'byte_order':'little','scalar_bits':64,'label_bits':32}
mesh=read_mesh(a.case/'constant/polyMesh',layout);n=mesh['cell_count'];times=[]
for folder in a.case.iterdir():
    try:t=float(folder.name)
    except ValueError:continue
    if t>0 and folder.is_dir() and all((folder/f).is_file() for f in ('T','rho','p','alpha.c4')):times.append((t,folder))
if not times:raise SystemExit('no_complete_checkpoint')
t,folder=max(times);fields={};hashes=[]
for name in ('T','p','rho','alpha.c4','lambda.c4','rho.air','rho.c4'):
    path=folder/name
    if not path.exists():continue
    before=hashlib.sha256(path.read_bytes()).hexdigest();values=read_field(path,layout)['internal']
    if len(values)==1:values=values*n
    if len(values)!=n:raise SystemExit('field_count')
    if hashlib.sha256(path.read_bytes()).hexdigest()!=before:raise SystemExit('checkpoint_changed_during_read')
    fields[name]=values;hashes.append({'path':str(path),'sha256':before})
indices=sorted(range(n),key=lambda i:fields['T'][i],reverse=True)[:5]
result={'captured_utc':datetime.now(timezone.utc).isoformat(),'case':str(a.case),'checkpoint_s':t,
    'cell_count':n,'files':hashes,'reader_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'extrema':{name:{'minimum':min(v),'maximum':max(v)} for name,v in fields.items()},
    'hottest_cells':[{'cell':i,'centre_m':mesh['cell_centres_m'][i],'volume_m3':mesh['cell_volumes_m3'][i],
        **{name:values[i] for name,values in fields.items()}} for i in indices],
    'status':'checkpoint_diagnostic_only_not_complete_gold',
    'limitation':'An extreme temperature can require model/numerical review even when fields remain finite and positive; no pressure threshold or field bound is fitted here.'}
a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
