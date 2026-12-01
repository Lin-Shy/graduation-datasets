"""Construct reviewed private numerical-reference inputs; never fabricate results.

All new geometric dimensions are benchmark-author designs, not paper values.
Upstream snapshots are immutable. Output directories must not already exist.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluator.task_loader import dump, sha256

COMMIT = '4e6ee07a0c1fc4629ee7206804f4f1fe802ec64c'
SUPPORTED={'A01','A03','A10'}|{f'B{i:02}-{v}' for i in (1,2,3,4,5,6,7,8,9,10) for v in ('parent','1','2')}


def header(obj, cls='dictionary'):
    return f'FoamFile {{ version 2.0; format ascii; class {cls}; object {obj}; }}\n'


def control(end, probes, write_interval=None):
    points = ' '.join('('+' '.join(map(str, p))+')' for p in probes)
    return header('controlDict') + f'''
application blastFoam;
startFrom startTime; startTime 0; stopAt endTime; endTime {end};
deltaT 1e-8; adjustTimeStep yes; maxCo 0.5; maxDeltaT 1e-6;
writeControl adjustableRunTime; writeInterval {write_interval or end/5};
writeFormat binary; writePrecision 12; writeCompression off;
timeFormat general; timePrecision 14; runTimeModifiable false;
functions
{{
    probes
    {{
        type probes;
        libs ("libsampling.so");
        writeControl timeStep; writeInterval 1;
        fields (p); probeLocations ({points});
        fixedLocations true; interpolationScheme cellPoint;
    }}
}}
'''


def b03(destination, variant):
    source = ROOT/'parent_cases/snapshots/twoChargeDetonation'
    shutil.copytree(source, destination)
    probes = [[.2,.55,0.], [.4,.55,0.], [.2,.25,0.], [.4,.25,0.]]
    end = .0005
    (destination/'system/controlDict').write_text(control(end, probes, 1e-4), encoding='utf8')
    edits = ['pressure probes; binary output at 0.1 ms; maxDeltaT 1 us; endTime unchanged']
    if variant == 'B03-1':
        path = destination/'system/setFieldsDict'
        text = path.read_text().replace('(0 0.55 0)', '(0 0.65 0)')
        path.write_text(text)
        path = destination/'constant/phaseProperties'
        path.write_text(path.read_text().replace('(0 0.55 0)', '(0 0.65 0)'))
        edits.append('RDX sphere and its initiation point y=0.65 m; TNT unchanged')
    if variant == 'B03-2':
        path = destination/'constant/phaseProperties'
        path.write_text(path.read_text().replace('pMin            5e5;', 'pMin            1e6;'))
        edits.append('TNT pressure activation cutoff 1 MPa; all other model coefficients unchanged')
    for path in (destination/'0').glob('*.orig'):
        shutil.copyfile(path, path.with_suffix(''))
    return {'condition_id': variant+'-author-v1', 'end_time_s': end,
            'probes_m': probes, 'changes': edits, 'source_commit': COMMIT,
            'model_limitation': 'Upstream README: TNT activation coefficients are illustrative, not calibrated TNT kinetics.',
            'plan': [['blockMesh'], ['setRefinedFields'], ['checkMesh'], ['blastFoam']]}


def structured_mesh(axes, solid, ground, closed=False):
    """Conformal multiblock 3D fluid mesh; omit entire solid voxels.

    axes are subdivision boundaries, not cell centres. Internal faces are
    shared by vertex identity. Solid interface faces are explicitly wall.
    """
    xs,ys,zs=axes
    vertices=[]; ids={}
    for k,z in enumerate(zs):
        for j,y in enumerate(ys):
            for i,x in enumerate(xs):
                ids[i,j,k]=len(vertices);vertices.append((x,y,z))
    fluid={(i,j,k) for k in range(len(zs)-1) for j in range(len(ys)-1) for i in range(len(xs)-1)
           if not solid((xs[i]+xs[i+1])/2,(ys[j]+ys[j+1])/2,(zs[k]+zs[k+1])/2)}
    blocks=[]; patches={'walls':[], 'outlet':[]}
    for i,j,k in sorted(fluid):
        corners=[(i,j,k),(i+1,j,k),(i+1,j+1,k),(i,j+1,k),
                 (i,j,k+1),(i+1,j,k+1),(i+1,j+1,k+1),(i,j+1,k+1)]
        v=[ids[c] for c in corners]
        blocks.append('hex ('+' '.join(map(str,v))+') (1 1 1) simpleGrading (1 1 1)')
        faces=[((-1,0,0),(0,4,7,3)),((1,0,0),(1,2,6,5)),
               ((0,-1,0),(0,1,5,4)),((0,1,0),(3,7,6,2)),
               ((0,0,-1),(0,3,2,1)),((0,0,1),(4,5,6,7))]
        for (di,dj,dk),f in faces:
            nb=(i+di,j+dj,k+dk)
            if nb in fluid: continue
            outside=not (0<=nb[0]<len(xs)-1 and 0<=nb[1]<len(ys)-1 and 0<=nb[2]<len(zs)-1)
            wall=closed or not outside or (ground and k==0 and dk==-1)
            patches['walls' if wall else 'outlet'].append('('+' '.join(str(v[q]) for q in f)+')')
    text=header('blockMeshDict')+'convertToMeters 1;\nvertices (\n'
    text+='\n'.join('('+' '.join(map(str,v))+')' for v in vertices)+');\nblocks (\n'
    text+='\n'.join(blocks)+');\nedges ();\nboundary (\n'
    for name,faces in patches.items():
        if faces: text+=f'{name} {{ type '+('wall' if name=='walls' else 'patch')+'; faces (\n'+'\n'.join(faces)+'); }\n'
    return text+');\nmergePatchPairs ();\n', {'cells':len(fluid),'wall_faces':len(patches['walls']),
                                              'open_faces':len(patches['outlet']), 'fluid_blocks':sorted(fluid)}


def regular(lo, hi, dx):
    return [round(lo+i*dx,9) for i in range(round((hi-lo)/dx)+1)]


def author_case(destination, ident, fine=False):
    source=ROOT/'parent_cases/snapshots/freeField'
    destination.mkdir(parents=True)
    for folder in ('0','constant','system'):
        (destination/folder).mkdir()
    for name in ('fvSchemes','fvSolution'):
        shutil.copyfile(source/'system'/name,destination/'system'/name)
    dx=.05 if not fine else .025
    ground=not ident.startswith('B01')
    closed=ident=='A10'
    centre=[0.,0.,.3] if ground else [0.,0.,0.]
    radius=.075
    end=.0015
    lo=[-.6,-.5,0.] if ground else [-.6,-.6,-.6]
    hi=[1.4,.5,.8] if ground else [.6,.6,.6]
    boxes=[]
    probes=[[.2,0.,.3],[.7,0.,.3],[1.,0.,.3]]
    if ident=='B01-1': radius=.1
    elif ident=='B01-2':
        centre=[.1,.05,0.]
        probes=[[.3,.05,0.],[.4,.25,0.],[.5,.05,.2]]
    if ident.startswith('B01'):
        end=.0005
        lo=[-3.,-3.,-3.];hi=[3.,3.,3.]
        if ident!='B01-2': probes=[[.2,0.,0.],[.3,0.,0.],[.4,0.,0.]]
    if ident=='A01':
        boxes=[([.3,-.3,0.],[.5,-.05,.5]),([.7,.05,0.],[.95,.35,.65])]
        probes=[[.2,0.,.3],[.6,-.2,.3],[1.1,.2,.3]]
    if ident=='A10':
        # Two 0.6x0.6x0.6 m chambers with a 0.4x0.2x0.2 m connector.
        lo=[-.4,-.3,0.];hi=[1.2,.3,.6];centre=[-.1,0.,.3];end=.003
        probes=[[-.2,.1,.3],[.4,0.,.3],[.9,.1,.3]]
    if ident.startswith('B02'):
        centre[2]=.2 if ident=='B02-1' else .3
        if ident=='B02-2':centre[0]=-.15
        probes=[[.2,0.,.025],[.5,0.,.025],[.8,0.,.025]]
    if ident.startswith(('B04','B10')):
        height=.6 if ident=='B04-1' else .45
        boxes=[([.3,-.4,0.],[.35,.4,height])]
        if ident.startswith('B10'):
            second=.7 if ident=='B10-1' else .6
            boxes.append(([second,-.4,0.],[second+.05,.4,.45]))
            end=.003  # retain a long window for inter-wall returns; must verify peaks
        if ident in {'B04-2','B10-2'}:centre[0]=-.2
        probes=[[.2,0.,.3],[.45,0.,.3],[1.,0.,.3]]
    if ident.startswith('B05'):
        height=.65 if ident=='B05-1' else .5
        boxes=[([.3,-.2,0.],[.7,.2,height])]
        if ident=='B05-2':centre[1]=-.2
        probes=[[.2,0.,.3],[.5,.3,.3],[.9,0.,.3]]
    if ident.startswith('B06'):
        gap=.2 if ident=='B06-1' else .1
        boxes=[([.3,-.35,0.],[.5,-.1,.5]),([.5+gap,-.35,0.],[.7+gap,-.1,.5]),
               ([.3,.1,0.],[.5,.35,.5])]
        if ident=='B06-2':boxes[2]=([.65,.1,0.],[.85,.35,.5])
        probes=[[.2,0.,.3],[.6,0.,.3],[1.1,0.,.3]]
    if ident.startswith('B08'):
        width=.3 if ident=='B08-1' else .4
        height=.65 if ident=='B08-2' else .5
        boxes=[([.2,-.5,0.],[1.2,-width/2,height]),([.2,width/2,0.],[1.2,.5,height])]
        probes=[[.3,0.,.3],[.7,0.,.3],[1.1,0.,.3]]
    room=ident.startswith('B09')
    opening=.3 if ident=='B09-1' else .2
    if room:
        centre=[0.,0.,.3]
        if ident=='B09-2':centre[1]=.1
        probes=[[.1,.1,.3],[.45,0.,.3],[.8,0.,.3]]
        # Finite thickness walls; front door connects interior and exterior.
        boxes=[([-.4,-.35,0.],[-.35,.35,.65]),
               ([-.4,-.35,0.],[.45,-.3,.65]),([-.4,.3,0.],[.45,.35,.65]),
               ([-.4,-.35,.6],[.45,.35,.65]),
               ([.4,-.35,0.],[.45,-opening/2,.6]),([.4,opening/2,0.],[.45,.35,.6])]
    def solid(x,y,z):
        if ident=='A10':
            return .2<x<.6 and not (-.1<y<.1 and .2<z<.4)
        return any(all(a[q]<[x,y,z][q]<b[q] for q in range(3)) for a,b in boxes)
    # Insert all geometric discontinuities into the grid, including thin obstacles.
    axes=[regular(a,b,dx) for a,b in zip(lo,hi)]
    if ident.startswith('B01'):
        # Resolve the source locally and move open boundaries well away from
        # the gauges; domain sensitivity is still required, never assumed.
        inner=regular(-.25,.25,.0125 if fine else .025)
        positive=[.3,.35,.4,.5,.6,.8,1.,1.5,2.,3.]
        axes=[sorted([-x for x in positive]+inner+positive) for _ in range(3)]
    for a,b in boxes:
        for q in range(3):axes[q]=sorted(set(axes[q]+[round(a[q],9),round(b[q],9)]))
    mesh,quality=structured_mesh(axes,solid,ground,closed)
    (destination/'system/blockMeshDict').write_text(mesh)
    (destination/'system/controlDict').write_text(control(end,probes))
    for p in (source/'0').glob('*.orig'):
        name=p.name.removesuffix('.orig')
        text=p.read_text()
        # All boundary conditions explicitly derived, no hidden ground/symmetry.
        text=text[:text.index('boundaryField')]
        bc='slip' if name=='U' else 'zeroGradient'
        out='pressureWaveTransmissive' if name=='p' else 'zeroGradient'
        text+=f'boundaryField {{ walls {{ type {bc}; }} outlet {{ type {out};'
        if name=='p':text+=' value $internalField;'
        text+=' } }\n'
        (destination/'0'/name).write_text(text)
    phase=(source/'constant/phaseProperties').read_text()
    phase=re.sub(r'points\s*\([^;]*;', 'points (('+' '.join(map(str,centre))+'));', phase)
    (destination/'constant/phaseProperties').write_text(phase)
    (destination/'constant/dynamicMeshDict').write_text(header('dynamicMeshDict')+'dynamicFvMesh staticFvMesh;\n')
    # A static finite-volume grid makes source resolution explicit and reproducible.
    (destination/'system/setFieldsDict').write_text(header('setFieldsDict')+f'''
defaultFieldValues (volScalarFieldValue alpha.c4 0);
regions (sphereToCell {{ centre ({' '.join(map(str,centre))}); radius {radius};
fieldValues (volScalarFieldValue alpha.c4 1); }});
''')
    return {'condition_id':ident+'-author-v1','end_time_s':end,'probes_m':probes,
            'source_commit':COMMIT,'provenance':'Benchmark author design, not a reconstruction of a published experiment',
            'geometry':{'domain_min_m':lo,'domain_max_m':hi,'obstacles_m':boxes,'closed':closed,
                        'ground':ground,'mesh_spacing_m':(.0125 if fine else .025) if ident.startswith('B01') else dx,
                        'axis_boundaries_m':axes,'mesh_report':quality},
            'source':{'centre_m':centre,'sphere_radius_m':radius,'density_kg_m3':1601,
                      'specific_representation':'upstream c4 Murnaghan/JWL, linear activation, E0=9e9 J/m3, vDet=7850 m/s'},
            'limitations':['Coarse source discretisation: sensitivity review required before acceptance.',
                           'Rigid inviscid boundaries; no structural response, no experimental accuracy claim.'],
            'plan':[['blockMesh'],['setFields'],['checkMesh'],['blastFoam']]}


def build(destination, ident, fine=False):
    if ident not in SUPPORTED:raise ValueError('unsupported_scenario:'+ident)
    if destination.exists():raise ValueError('destination_exists: never overwrite previous construction')
    record=(b03(destination,ident) if ident.startswith('B03') else
            historical_internal(destination,ident) if ident.startswith('B07') else
            cylinder_a03(destination,fine) if ident=='A03' else author_case(destination,ident,fine))
    record['builder_sha256']=sha256(Path(__file__))
    files=[{'path':p.relative_to(destination).as_posix(),'sha256':sha256(p)}
           for p in sorted(destination.rglob('*')) if p.is_file()]
    record['input_files']=files
    record['input_identity_sha256']=hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()
    record['condition_id']=ident+'-'+record['input_identity_sha256'][:16]
    dump(destination.parent/(destination.name+'-build.json'),record)
    return record


def historical_internal(destination, ident):
    """Migrate historical upstream geometry, not an unverified tutorial alias."""
    commit='e12c418f42d5bdbb8ed7d827f2c820a0a4448dcb'
    old=ROOT/'parent_cases/historical'/commit/'validation/expValidation'
    modern=ROOT/'parent_cases/snapshots/freeField'
    destination.mkdir(parents=True)
    for folder in ('0','constant','system'):(destination/folder).mkdir()
    for name in ('fvSchemes','fvSolution'):shutil.copyfile(modern/'system'/name,destination/'system'/name)
    mesh=(old/'system/blockMeshDict').read_text()
    if ident=='B07-2':mesh=mesh.replace('Y1      0.182;','Y1      0.200;')
    (destination/'system/blockMeshDict').write_text(mesh)
    centre=.75 if ident=='B07-1' else .9
    phase=(modern/'constant/phaseProperties').read_text()
    phase=re.sub(r'points\s*\([^;]*;',f'points (({centre} 0 0));',phase)
    phase=phase.replace('vDet       7850;','vDet       9000;').replace('101298','100000')
    (destination/'constant/phaseProperties').write_text(phase)
    (destination/'constant/dynamicMeshDict').write_text(header('dynamicMeshDict')+'dynamicFvMesh staticFvMesh;\n')
    for p in (modern/'0').glob('*.orig'):
        name=p.name.removesuffix('.orig');text=p.read_text().split('boundaryField')[0]
        if name=='p':text=text.replace('101298','100000')
        if name=='T':text=text.replace('uniform 300','uniform 284.2392565')
        bc='slip' if name=='U' else 'zeroGradient'
        text+=f'boundaryField {{ walls {{ type {bc}; }} outlet {{ type zeroGradient; }} front {{ type wedge; }} back {{ type wedge; }} }}\n'
        (destination/'0'/name).write_text(text)
    (destination/'system/setFieldsDict').write_text(header('setFieldsDict')+f'''
defaultFieldValues (volScalarFieldValue alpha.c4 0);
regions (sphereToCell {{ centre ({centre} 0 0); radius 0.0255;
fieldValues (volScalarFieldValue alpha.c4 1); }});
''')
    probes=[[.001,.106,0],[.45,.253,0],[1.35,.253,0],[1.99,.181,0],
            [2.61,.181,0],[3.3,.001,0],[4.3,.001,0],[5.3,.181,0],[5.61,.181,0]]
    (destination/'system/controlDict').write_text(control(.005,probes,.001))
    return {'condition_id':ident+'-historical-migration','source_commit':COMMIT,'historical_commit':commit,
            'end_time_s':.005,'probes_m':probes,'baseline_pa':100000.,
            'source':{'centre_m':[centre,0,0],'radius_m':.0255,'initiation_speed_m_s':9000},
            'migration':['historical MieGruneisenEOSProperties replaced by current phaseProperties schema',
                'JWL A/B/R1/R2/omega/rho0/E0 retained; linear activation mapped to 9000 m/s',
                'static 5 mm historical mesh; added current temperature field; no downloaded Allrun executed'],
            'limitations':['Historical README links Joachim; original report, experimental scale, sensor total/static definitions unverified.',
                'These point probes are numerical observations and cannot be labelled validated ERDC measurement mappings.'],
            'plan':[['blockMesh'],['setFields'],['checkMesh'],['blastFoam']]}


def cylinder_a03(destination,fine=False):
    """Axisymmetric rigid tube with both ends and an exterior ambient region."""
    source=ROOT/'parent_cases/snapshots/freeField'
    destination.mkdir(parents=True)
    for folder in ('0','constant','system'):(destination/folder).mkdir()
    for name in ('fvSchemes','fvSolution'):shutil.copyfile(source/'system'/name,destination/'system'/name)
    dx=.00125 if fine else .0025
    xs=sorted(set(regular(-2.,2.,.01)+regular(-.05,.05,dx)))
    rs=regular(0.,.1,dx)+[.125,.15,.2,.3,.5]
    theta=math.radians(2.5);verts=[];ids={}
    for i,x in enumerate(xs):
        for j,r in enumerate(rs):
            for k,sign in enumerate((-1,1)):
                if r==0 and k==1:ids[i,j,k]=ids[i,j,0];continue
                ids[i,j,k]=len(verts);verts.append((x,r*math.cos(theta),sign*r*math.sin(theta)))
    fluid={(i,j) for i in range(len(xs)-1) for j in range(len(rs)-1)
           if not (abs((xs[i]+xs[i+1])/2)<1.5 and .1<(rs[j]+rs[j+1])/2<.125)}
    patches={k:[] for k in ('pipe','outlet','front','back')};blocks=[]
    for i,j in sorted(fluid):
        v=[ids[i,j,0],ids[i+1,j,0],ids[i+1,j+1,0],ids[i,j+1,0],
           ids[i,j,1],ids[i+1,j,1],ids[i+1,j+1,1],ids[i,j+1,1]]
        blocks.append('hex ('+' '.join(map(str,v))+') (1 1 1) simpleGrading (1 1 1)')
        patches['back'].append([v[q] for q in (0,3,2,1)])
        patches['front'].append([v[q] for q in (4,5,6,7)])
        for di,dj,f in [(-1,0,(0,4,7,3)),(1,0,(1,2,6,5)),(0,-1,(0,1,5,4)),(0,1,(3,7,6,2))]:
            if j==0 and dj==-1:continue  # collapsed axis is not a boundary face
            nb=i+di,j+dj
            if nb in fluid:continue
            outside=not (0<=nb[0]<len(xs)-1 and 0<=nb[1]<len(rs)-1)
            patches['outlet' if outside else 'pipe'].append([v[q] for q in f])
    text=header('blockMeshDict')+'convertToMeters 1;\nvertices ('
    text+='\n'.join('('+' '.join(map(str,v))+')' for v in verts)+');\nblocks ('+'\n'.join(blocks)+');\nedges ();\nboundary ('
    for name,faces in patches.items():
        kind='wedge' if name in ('front','back') else 'wall' if name=='pipe' else 'patch'
        text+=name+' { type '+kind+'; faces ('+'\n'.join('('+' '.join(map(str,f))+')' for f in faces)+'); }\n'
    (destination/'system/blockMeshDict').write_text(text+'); mergePatchPairs ();\n')
    phase=(source/'constant/phaseProperties').read_text()
    phase=re.sub(r'points\s*\([^;]*;','points ((0 0 0));',phase)
    phase=phase.replace('vDet       7850;','vDet       8193;').replace('101298','101300')
    (destination/'constant/phaseProperties').write_text(phase)
    (destination/'constant/dynamicMeshDict').write_text(header('dynamicMeshDict')+'dynamicFvMesh staticFvMesh;\n')
    for p in (source/'0').glob('*.orig'):
        name=p.name.removesuffix('.orig');t=p.read_text().split('boundaryField')[0]
        if name=='p':t=t.replace('101298','101300')
        if name=='T':t=t.replace('uniform 300','uniform '+str(101300/(1.225*.4*718)))
        bc='slip' if name=='U' else 'zeroGradient'
        out='pressureWaveTransmissive' if name=='p' else 'zeroGradient'
        t+=f'boundaryField {{ pipe {{ type {bc}; }} outlet {{ type {out};'
        if name=='p':t+=' value $internalField;'
        t+=' } front { type wedge; } back { type wedge; } }\n'
        (destination/'0'/name).write_text(t)
    radius=(3*.022/(4*math.pi*1601))**(1/3)
    (destination/'system/setFieldsDict').write_text(header('setFieldsDict')+f'''
defaultFieldValues (volScalarFieldValue alpha.c4 0);
regions (sphereToCell {{ centre (0 0 0); radius {radius};
fieldValues (volScalarFieldValue alpha.c4 1); }});
''')
    # Actual surface locations of a 5-degree faceted wedge, not nominal planar y=.1.
    probes=[[x,.1*math.cos(theta),0.] for x in (.6,1.3,1.4)]
    c=control(.004,probes,.001).replace('type probes;','type patchProbes; patchName pipe;')
    (destination/'system/controlDict').write_text(c)
    return {'condition_id':'A03-cylinder','end_time_s':.004,'baseline_pa':101300.,'probes_m':probes,
        'source_commit':COMMIT,'source':{'nominal_C4_kg':.020,'author_cap_equivalent_C4_kg':.002,
            'total_numerical_mass_kg':.022,'radius_m':radius,'detonation_speed_m_s':8193},
        'geometry':{'inner_radius_m':.1,'outer_radius_m':.125,'tube_half_length_m':1.5,
            'domain_axial_m':[-2,2],'domain_radial_m':[0,.5],'wedge_degrees':5.,'cells':len(fluid),
            'source_cell_spacing_m':dx,'external_region_included':True},
        'evidence':'Kristoffersen PDFp3 Fig2; material constants Table2 PDFp6; window first4ms from section3.2.4',
        'sampling_kind':'wall_static_pressure','probe_function':'patchProbes',
        'limitations':['blastFoam two-phase Murnaghan/JWL + ideal air is distinct from the paper single JWLS mixture model.',
            'Equivalent cap mass is a fixed author assumption from approximate2g, not an independently measured value.',
            'Finite source resolution, faceting, exterior boundary sensitivity and wall sampling need review.',
            'No fitted time translation; experimental absolute time/baseline still unresolved.'],
        'plan':[['blockMesh'],['setFields'],['checkMesh'],['blastFoam']]}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--task',required=True)
    p.add_argument('--destination',type=Path,required=True);p.add_argument('--fine',action='store_true')
    a=p.parse_args();r=build(a.destination,a.task,a.fine)
    print(json.dumps({k:v for k,v in r.items() if k not in ('input_files','geometry')},indent=2))
