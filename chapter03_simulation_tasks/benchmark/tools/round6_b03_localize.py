"""Locate actual B03 phase-closure defects on each state's own mesh."""
from pathlib import Path
import math,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.foam_mesh import read_mesh
from tools.check_reference_physics import scalar_values
from tools.audit_reference_runs import LAYOUT
OUT=ROOT/'references/review/round6/B03';OUT.mkdir(exist_ok=True)
def proof(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)}
rows=[]
for tid in ('B03-1','B03-2'):
    original=ROOT/'references/runs/20261022-v1'/tid;static=ROOT/'references/runs/20261025-b03-static-diagnostic-v2'/(tid+'-static-initial-mesh')
    states=[];rule=load(ROOT/f'references/contracts/{tid}.yaml').get('phase_closure');limit=rule['maximum_absolute_residual'] if rule else 0.
    for case,clock in [(original,.0001),(original,.0005),(static,.0001)]:
        folders=[]
        for p in case.iterdir():
            try:t=float(p.name)
            except ValueError:continue
            if p.is_dir():folders.append((t,p))
        d=next(p for t,p in folders if t==clock);meshes=[(-1.,case/'constant/polyMesh')]+[(t,p/'polyMesh') for t,p in folders if t<=clock and (p/'polyMesh').exists()]
        mp=max(meshes,key=lambda x:x[0])[1];mesh=read_mesh(mp,LAYOUT);n=mesh['cell_count'];fields={}
        for name in ['alpha.RDX','alpha.tnt','alpha.gas','rho','p','T','lambda.RDX','lambda.tnt']:
            if (d/name).exists():fields[name]=scalar_values(d/name,n)
        residual=[math.fsum(fields['alpha.'+p][i] for p in ('RDX','tnt','gas'))-1 for i in range(n)]
        imax=max(range(n),key=lambda i:abs(residual[i]));v=mesh['cell_volumes_m3'];bad=[i for i in range(n) if abs(residual[i])>limit]
        states.append({'case':case.relative_to(ROOT).as_posix(),'time_s':clock,'cells':n,'mesh':mp.relative_to(ROOT).as_posix(),
            'maximum_absolute_residual':abs(residual[imax]),'signed_residual_range':[min(residual),max(residual)],
            'volume_weighted_signed_residual':math.fsum(r*w for r,w in zip(residual,v))/math.fsum(v),
            'volume_weighted_absolute_residual':math.fsum(abs(r)*w for r,w in zip(residual,v))/math.fsum(v),
            'cells_with_nonzero_residual' if rule is None else 'cells_exceeding_existing_contract_limit':len(bad),
            'existing_unfrozen_contract_limit':limit if rule else None,
            'count_scope':'Exact nonzero residual count when no contract limit exists, including roundoff; not a new binary acceptance criterion.' if rule is None else 'Existing contract rule, not fitted to these fields.',
            'affected_volume_m3':math.fsum(v[i] for i in bad),'affected_mixture_mass_kg':math.fsum(fields['rho'][i]*v[i] for i in bad),
            'worst_cell':{'cell_index_on_this_mesh':imax,'position_m':mesh['cell_centres_m'][imax],'signed_closure_residual':residual[imax],
                'volume_m3':v[imax],**{k:a[imax] for k,a in fields.items()}},
            'files':[proof(d/k) for k in fields]+[proof(mp/f) for f in ('points','faces','owner','neighbour')]})
    row={'task_id':tid,'states':states,'original_raw_results_modified':False,
        'scope':'Closure, affected mixture mass and a native cell witness. Original dynamic and static states each use their own actual mesh; cell indices are never matched across different meshes. A closure/activation association is not a unique causal proof.',
        'scientific_approval':'pending','original_task_passed':False}
    dump(OUT/(tid+'.json'),row);rows.append(row);print(tid,[(r['time_s'],r['maximum_absolute_residual']) for r in states],flush=True)
dump(OUT/'index.json',{'tasks':[{'task_id':r['task_id'],'evidence':proof(OUT/(r['task_id']+'.json'))} for r in rows],
    'phase_closure_resolved':False,'AMR_is_not_necessary_for_observed_failure':True})
