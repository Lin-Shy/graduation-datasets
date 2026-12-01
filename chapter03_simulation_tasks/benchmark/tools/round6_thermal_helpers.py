from pathlib import Path
import csv,math
ROOT=Path(__file__).resolve().parents[1]
from evaluator.task_loader import load,sha256
from evaluator.foam_mesh import read_mesh
from evaluator.foam_fields import read_field
from tools.check_reference_physics import scalar_values
from tools.audit_reference_runs import LAYOUT
def proof(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)}
def readcsv(p):
    with p.open() as f:return [{k:float(v) for k,v in r.items()} for r in csv.DictReader(f)]
def equal_outputs(a,b):
    ra=load(a.parent/(a.name+'-run.json'));rb=load(b.parent/(b.name+'-run.json'))
    fa={r['path']:r['sha256'] for r in ra['output_files']};fb={r['path']:r['sha256'] for r in rb['output_files']}
    return {'common_output_files':len(fa.keys()&fb.keys()),'changed_common_files':sorted(k for k in fa.keys()&fb.keys() if fa[k]!=fb[k]),
        'additional_files':sorted(fb.keys()-fa.keys()),'both_receipts':[proof(a.parent/(a.name+'-run.json')),proof(b.parent/(b.name+'-run.json'))]}
def transient_energy(case):
    mesh=read_mesh(case/'constant/polyMesh',LAYOUT);n=mesh['cell_count'];rows=[]
    for d in case.iterdir():
        try:t=float(d.name)
        except ValueError:continue
        if t<=0 or not(d/'rhoE').exists():continue
        re=scalar_values(d/'rhoE',n);p=scalar_values(d/'p',n);T=scalar_values(d/'T',n)
        rows.append({'time_s':t,'domain_total_conserved_energy_J':math.fsum(x*v for x,v in zip(re,mesh['cell_volumes_m3'])),
            'Tmin_K':min(T),'Tmax_K':max(T),'pmax_Pa':max(p),'files':[proof(d/f) for f in ('rhoE','p','T')]})
    return sorted(rows,key=lambda x:x['time_s'])
