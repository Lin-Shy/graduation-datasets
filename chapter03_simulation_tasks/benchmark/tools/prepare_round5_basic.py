"""Build separate, task-matched numerical verification cases; never replace Gold.

The observation functions do not change fluxes or governing equations. Boundary
fluxes are end-of-step diagnostics, not RK-stage exact conservation integrals.
"""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import math
import shutil
import sys
import tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from tools.build_gold_cases import structured_mesh,header
from tools.conservative_source import regions

GROUP='20261025-basic-r5-v3'
OBS='''
    massHistory
    {
        type volFieldValue; libs ("libfieldFunctionObjects.so");
        regionType all; operation volIntegrate;
        fields (rho alphaRho.c4 alphaRho.air rhoE);
        writeFields false; log false;
        writeControl timeStep; writeInterval 1;
    }
    outletFlux
    {
        type surfaceFieldValue; libs ("libfieldFunctionObjects.so");
        regionType patch; name outlet; operation sum;
        fields (rhoPhi alphaRhoPhi.c4 alphaRhoPhi.air rhoEPhi);
        writeFields false; log false;
        writeControl timeStep; writeInterval 1;
    }
    minimumHistory
    {
        type volFieldValue; libs ("libfieldFunctionObjects.so");
        regionType all; operation min;
        fields (p rho T alpha.c4 lambda.c4); writeFields false; log false;
        writeControl timeStep; writeInterval 1;
    }
    maximumHistory
    {
        type volFieldValue; libs ("libfieldFunctionObjects.so");
        regionType all; operation max;
        fields (p rho T alpha.c4 lambda.c4); writeFields false; log false;
        writeControl timeStep; writeInterval 1;
    }
'''

def axes_at_spacing(geometry,dx):
    axes=[]
    for q,(lo,hi) in enumerate(zip(geometry['domain_min_m'],geometry['domain_max_m'])):
        # Geometric discontinuities are exact; subdivision happens inside each
        # physical segment. This is not an assertion of a uniform GCI ratio.
        knots=sorted(set([lo,hi]+[box[k][q] for box in geometry['obstacles_m'] for k in (0,1)
                                 if lo<box[k][q]<hi]))
        row=[]
        for a,b in zip(knots,knots[1:]):
            n=math.ceil((b-a)/dx-1e-9)
            row.extend(round(a+(b-a)*i/n,12) for i in range(n))
        axes.append(row+[hi])
    return axes

def prepare(task,check):
    parent=ROOT/'references/construction'/('20261022-fixed-'+task[:3].lower())
    out=ROOT/'references/construction'/GROUP
    name=task+'-'+check;case=out/name
    if case.exists():
        b=load(out/(name+'-build.json'))
        if any(sha256(case/x['path'])!=x['sha256'] for x in b['input_files']):
            raise ValueError('existing_input_changed:'+name)
        return {'group':GROUP,'case':name,'wall_seconds':7200 if check=='space' else 3600}
    b=copy.deepcopy(load(parent/(task+'-build.json')))
    shutil.copytree(parent/task,case)
    b['verification_of']={'task_id':task,'build_path':(parent/(task+'-build.json')).relative_to(ROOT).as_posix(),
        'build_sha256':sha256(parent/(task+'-build.json')),'check':check,
        'not_a_replacement_gold':True}
    geom=b['geometry']
    if check in ('space','boundary'):
        if check=='space':
            axes=axes_at_spacing(geom,geom['mesh_spacing_m']/1.5)
            geom['mesh_spacing_m']/=1.5
        else:
            # Add 0.2 m to every open outer direction; original internal mesh,
            # rigid obstacles and ground remain at exactly the original points.
            axes=copy.deepcopy(geom['axis_boundaries_m'])
            for q in range(3):
                lo,hi=axes[q][0],axes[q][-1];dx=.05
                if q!=2:axes[q]=[round(lo-dx*i,12) for i in range(4,0,-1)]+axes[q]
                axes[q]+=[round(hi+dx*i,12) for i in range(1,5)]
            geom['domain_min_m']=[a[0] for a in axes];geom['domain_max_m']=[a[-1] for a in axes]
        boxes=geom['obstacles_m']
        def solid(x,y,z):return any(all(a<d<b for a,d,b in zip(lo,(x,y,z),hi)) for lo,hi in boxes)
        mesh,report=structured_mesh(axes,solid,geom['ground'],geom['closed'])
        (case/'system/blockMeshDict').write_text(mesh,encoding='utf8')
        geom['axis_boundaries_m']=axes;geom['mesh_report']=report
        body,method=regions(geom,b['source']);b['source']['volume_initialisation']=method
        (case/'system/setFieldsDict').write_text(header('setFieldsDict')+
            'defaultFieldValues (volScalarFieldValue alpha.c4 0);\nregions (\n'+body+'\n);\n',encoding='utf8')
    control=(case/'system/controlDict').read_text(encoding='utf8')
    if check=='timehalf':
        control=control.replace('maxCo 0.5;','maxCo 0.25;').replace('maxDeltaT 1e-6;','maxDeltaT 5e-7;')
    # Keep original write cadence: field output adjusts actual dt in OpenFOAM.
    # Changing cadence would confound the repeatability/time-step comparisons.
    close=control.rfind('}')
    control=control[:close]+OBS+control[close:]
    (case/'system/controlDict').write_text(control,encoding='utf8')
    b['revision']='round5-'+check+'-20261025'
    b['input_files']=[{'path':p.relative_to(case).as_posix(),'sha256':sha256(p)} for p in sorted(case.rglob('*')) if p.is_file()]
    b['input_identity_sha256']=hashlib.sha256(json.dumps(b['input_files'],sort_keys=True).encode()).hexdigest()
    b['condition_id']=name+'-'+b['input_identity_sha256'][:16]
    b['verification_builder_sha256']=sha256(Path(__file__))
    dump(out/(name+'-build.json'),b)
    return {'group':GROUP,'case':name,'wall_seconds':7200 if check=='space' else 3600}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--tasks',nargs='+',default=[f'B{i:02}-{v}' for i in (2,4,5,8,9) for v in (1,2)])
    p.add_argument('--checks',nargs='+',choices=['repeat','timehalf','boundary','space'],default=['repeat','timehalf','boundary','space'])
    a=p.parse_args();jobs=[prepare(t,c) for t in a.tasks for c in a.checks]
    out=ROOT/'references/construction'/GROUP
    shutil.copyfile(ROOT/'tools/run_reference.py',out/'run_reference.py')
    dump(out/'plan.json',{'maximum_total_cpu_jobs':4,'maximum_wall_seconds':14400,'disk_reserve_bytes':2*1024**3,
        'kind':'operator_numerical_verification_no_agent','jobs':jobs})
    shutil.copyfile(ROOT/'tools/round5_remote_queue.py',out/'round5_remote_queue.py')
    with tarfile.open(out.with_name(GROUP+'-input.tar.gz'),'w:gz') as tar:
        for path in out.iterdir():tar.add(path,arcname=path.name)
    print(json.dumps({'group':GROUP,'jobs':len(jobs),'cells':{j['case']:load(out/(j['case']+'-build.json'))['geometry']['mesh_report']['cells'] for j in jobs}}))
