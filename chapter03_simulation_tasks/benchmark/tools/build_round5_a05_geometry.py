"""Build source-bound four-cube geometry and surface-sensor identities only."""
from pathlib import Path
from collections import Counter
import csv,math,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
out=ROOT/'references/construction/20261025-a05-geometry';out.mkdir(exist_ok=True)
t=load(ROOT/'tasks/A05/task.yaml')['agent_input']['target_conditions']
triangles=[];components=[]
def sub(a,b):return [x-y for x,y in zip(a,b)]
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def dot(a,b):return math.fsum(x*y for x,y in zip(a,b))
for box in t['boxes']:
    lo,hi=box['min_m'],box['max_m'];faces=[]
    for axis in range(3):
        q,r=[x for x in range(3) if x!=axis]
        for side in (0,1):
            points=[]
            for u,v in ((0,0),(1,0),(1,1),(0,1)):
                p=[0.,0.,0.];p[axis]=(lo,hi)[side][axis];p[q]=(lo,hi)[u][q];p[r]=(lo,hi)[v][r];points.append(tuple(p))
            normal=[0.,0.,0.];normal[axis]=2*side-1
            for indices in ((0,1,2),(0,2,3)):
                a,b,c=[points[i] for i in indices]
                if dot(cross(sub(b,a),sub(c,a)),normal)<0:b,c=c,b
                faces.append((a,b,c,normal))
    edges=Counter(tuple(sorted((a,b))) for tri in faces for a,b in ((tri[0],tri[1]),(tri[1],tri[2]),(tri[2],tri[0])))
    if set(edges.values())!={2}:raise ValueError('open_box')
    volume=math.fsum(dot(a,cross(b,c))/6 for a,b,c,_ in faces)
    analytic=math.prod(h-l for l,h in zip(lo,hi))
    if not math.isclose(volume,analytic,rel_tol=1e-12):raise ValueError('box_volume_orientation')
    components.append({'id':box['id'],'volume_m3':volume,'analytic_volume_m3':analytic,'watertight_edge_multiplicity':2});triangles+=faces
lines=['solid A05_source_bound_four_cubes']
for a,b,c,n in triangles:
    lines.extend([' facet normal '+' '.join(map(str,n)),'  outer loop'])
    lines += ['   vertex '+' '.join(f'{x:.15g}' for x in p) for p in (a,b,c)]
    lines+=['  endloop',' endfacet']
lines+=['endsolid A05_source_bound_four_cubes'];stl=out/'four_cubes.stl';stl.write_text('\n'.join(lines)+'\n',encoding='ascii')
rows=[]
for s in t['sensors']:
    point=s['position_m'];normal=s['normal_from_solid_to_fluid'];faces=[]
    if s['sensor_id'].startswith('FF'):
        if point[2]!=0 or normal!=[0,0,1]:raise ValueError('ground_sensor_map')
        kind='nominal_ground_flush_static';surface='ground'
    else:
        for box in t['boxes']:
            for axis in range(3):
                for side in (0,1):
                    coord=(box['min_m'],box['max_m'])[side][axis]
                    if abs(point[axis]-coord)<1e-12 and all(box['min_m'][q]-1e-12<=point[q]<=box['max_m'][q]+1e-12 for q in range(3)):
                        expected=[0,0,0];expected[axis]=2*side-1
                        if normal==expected:faces.append(box['id']+':'+('xyz'[axis])+('+' if side else '-'))
        if len(faces)!=1:raise ValueError('not_unique_sensor_surface:'+s['sensor_id'])
        kind='wall_or_roof_flush_static';surface=faces[0]
    rows.append({'sensor_id':s['sensor_id'],'position_m':point,'normal_from_solid_to_fluid':normal,'surface':surface,'sampling_kind':kind,
        'CFD_patch_extraction_verified':False,'arbitrary_point_offset_m':None})
mapping=out/'sensor_surface_map.csv'
with mapping.open('w',encoding='utf8',newline='') as f:
    w=csv.writer(f);w.writerow(('sensor_id','surface','x_m','y_m','z_m','nx','ny','nz','sampling_kind'))
    for r in rows:w.writerow([r['sensor_id'],r['surface'],*r['position_m'],*r['normal_from_solid_to_fluid'],r['sampling_kind']])
def proof(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)}
manifest={'task_id':'A05','reference_input_built':False,'gold_generated':False,'official_task_replacement':False,
    'artifact_kind':'source-bound obstacle and nominal surface sensor geometry only','coordinate_system':t['coordinate_system'],
    'source_position_m':t['source_m'],'source_geometry_or_material_model_built':False,
    'primary_geometry_evidence':{'pdf_page_1based':14,'printed_page':4,'figure':'2.1/2.2','box_side_m':2.3,'street_width_m':2.3,'small_charge_height_m':.2,
        'files':[proof(ROOT/'sources/round5/johansson-msb450-2012.pdf'),proof(ROOT/'sources/downloaded/johansson-pdf-20261022.pdf')]},
    'components':components,'triangles':len(triangles),'sensors':rows,'sensor_count':len(rows),
    'ground_board_thickness_m':None,'probe_execution_verified':False,'formal_experiment_scoring_eligible':False,
    'new_source_table':proof(ROOT/'references/experiments/round5-johansson-msb450-shot10/source-and-applicability.json'),
    'limitations':['Existing25-sensor transcription checked for face/normal consistency, not independent instrument-coordinate metrology.',
        'FF sensor nominal z=0 preserves existing ground-plane convention; wooden gauge-board thickness remains unreported.',
        'No arbitrary epsilon probe displacement; actual boundary patch sampling and solver mapping still need execution.',
        'No C4 substitution, purePETN/m46 equivalence claim, full material model or complete CFD pressure history.'],
    'files':[proof(stl),proof(mapping)]}
dump(out/'geometry-and-sensor-evidence.json',manifest)
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
fig,ax=plt.subplots(figsize=(10,7))
for b in t['boxes']:
    x,y,_=b['min_m'];X,Y,_=b['max_m'];ax.add_patch(Rectangle((x,y),X-x,Y-y,fc='#dae8f1',ec='#385a6f'));ax.text((x+X)/2,(y+Y)/2,b['id'],ha='center',fontsize=18)
for s in rows:
    x,y,z=s['position_m'];ax.plot(x,y,'o',ms=3,color='#b04b35');ax.annotate(s['sensor_id'],(x,y),xytext=(4,4 if z<.5 else -10),textcoords='offset points',fontsize=6)
ax.plot(0,0,'*',color='black',ms=12);ax.text(.1,-.3,'#4 / z=0.20m',fontsize=9)
ax.set(xlim=(-7.5,4.2),ylim=(-4,4.3),xlabel='x (m)',ylabel='y (m)',title='A05 four-cube geometry / nominal surface sensor mapping / no Gold');ax.set_aspect('equal');ax.grid(alpha=.2)
fig.tight_layout();fig.savefig(out/'geometry-and-sensors.png',dpi=150);plt.close(fig)
print('A05 built48 triangles,4 watertight components,25 face/normal-consistent sensor identities; no full material input or Gold')
