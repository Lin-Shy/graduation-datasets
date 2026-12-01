"""Source-bound relative obstacle geometry; no source, EOS or full Gold claim."""
from pathlib import Path
import csv,json,math,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
out=ROOT/'references/construction/20261025-a02-relative-geometry';out.mkdir(exist_ok=True)
def proof(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)}
def sub(a,b):return [x-y for x,y in zip(a,b)]
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def dot(a,b):return math.fsum(x*y for x,y in zip(a,b))
radius=.2;length=1.6;n=90;triangles=[]
def point(i,y):
    t=math.pi*i/n
    return (round(-radius*math.cos(t),14),y,round(radius*math.sin(t),14))
def add(a,b,c,direction):
    normal=cross(sub(b,a),sub(c,a))
    if dot(normal,direction)<0:b,c=c,b;normal=[-v for v in normal]
    mag=math.sqrt(dot(normal,normal))
    if mag==0:raise ValueError('degenerate_triangle')
    triangles.append((a,b,c,[v/mag for v in normal]))
for i in range(n):
    a,b=point(i,-length/2),point(i+1,-length/2);c,d=point(i+1,length/2),point(i,length/2)
    middle=[(a[q]+b[q]+c[q]+d[q])/4 for q in range(3)];normal=[middle[0],0,middle[2]]
    add(a,b,c,normal);add(a,c,d,normal)
    for y,sign in ((-length/2,-1),(length/2,1)):
        add((0.,y,0.),point(i,y),point(i+1,y),(0,sign,0))
for a,b in ((-radius,0.),(0.,radius)):
    p,q,r,s=(a,-length/2,0.),(b,-length/2,0.),(b,length/2,0.),(a,length/2,0.)
    add(p,q,r,(0,0,-1));add(p,r,s,(0,0,-1))
from collections import Counter
edges=Counter()
for a,b,c,_ in triangles:
    for u,v in ((a,b),(b,c),(c,a)):edges[tuple(sorted((u,v)))]+=1
if set(edges.values())!={2}:raise ValueError('nonmanifold_or_open_STL')
volume=math.fsum(dot(a,cross(b,c))/6 for a,b,c,_ in triangles)
analytic=math.pi*radius**2*length/2
stl=out/'hemicylinder_relative_frame.stl'
lines=['solid IRSN_relative_obstacle_geometry_only']
for a,b,c,normal in triangles:
    lines.append(' facet normal '+' '.join(f'{x:.15g}' for x in normal));lines.append('  outer loop')
    for p in (a,b,c):lines.append('   vertex '+' '.join(f'{x:.15g}' for x in p))
    lines.extend(('  endloop',' endfacet'))
lines.append('endsolid IRSN_relative_obstacle_geometry_only');stl.write_text('\n'.join(lines)+'\n',encoding='ascii')
sensors=[]
for angle,sid in zip((30,60,90,120,150),('K3','K4','K6','K7','K8')):
    t=math.radians(angle);normal=[-math.cos(t),0.,math.sin(t)]
    sensors.append({'paper_sensor_id':sid,'digitized_sensor_id':'central_row_'+str(angle)+'deg','angle_deg':angle,
        'position_relative_axis_m':[radius*v for v in normal],'outward_normal_toward_fluid':normal,
        'sampling_kind':'curved_wall_flush_static_pressure','sensor_technology':'Kistler piezoelectric',
        'global_position_m':None,'global_source_frame_mapping_verified':False})
csvpath=out/'central_row_sensor_relative_map.csv'
with csvpath.open('w',newline='',encoding='utf8') as f:
    w=csv.writer(f);w.writerow(('paper_sensor_id','digitized_sensor_id','angle_deg','x_relative_m','y_relative_m','z_relative_m','nx','ny','nz'))
    for s in sensors:w.writerow([s['paper_sensor_id'],s['digitized_sensor_id'],s['angle_deg'],*s['position_relative_axis_m'],*s['outward_normal_toward_fluid']])
figures=[ROOT/f'references/review/round5/source-figures/gavart-page{i}.png' for i in (3,4,7,8,9)]
figures.append(ROOT/'references/review/round5/source-figures/gavart-figure4-detail.png')
manifest={'task_id':'A02','artifact_kind':'relative_geometry_and_sensor_mapping_only','gold_generated':False,
    'official_task_replacement':False,'reference_input_built':False,'formal_experimental_scoring_eligible':False,
    'coordinate_convention':'Right-handed local frame: cylinder axis along+y, ground z=0, upstream foot x=-0.2. Origin is geometric axis midpoint on ground, not a verified global blast-source origin.',
    'primary_source':{'doi':'10.1007/s00193-023-01135-4','printed_pages':[288,289,290,293,294,295],
        'files':[proof(ROOT/'sources/downloaded/round3-gavart.pdf'),proof(ROOT/'sources/downloaded/round3-gavart-fulltext.txt'),*[proof(p) for p in figures]],
        'geometry_basis':'Section2.1 gives400mm diameter and1.60m length. Page289 identifies central-row K3,K4,K6,K7,K8; Figure14 gives upstream position1 at30deg; Figure16 selected IRSN0.27m.'},
    'pressure_quantity':{'definition':'peak gauge overpressure divided by the test ambient absolute pressure','dimension':'1',
        'basis':'Printed page293 immediately below equation3 explicitly defines Pmax as peak overpressure and Patm as ambient pressure; Figure16 uses the same Pmax/Patm ordinate.',
        'conversion_rule':'Compute max(p_absolute-p_ambient)/p_ambient only after independent same-test p_ambient is known; never assume1bar.',
        'same_test_ambient_pressure_pa':None,'pressure_ratio_denotes_absolute_pressure_ratio':False},
    'source_constraints':{'Hexomax_mass_kg':.0415,'source_shape':'hemisphere','detonator':'SA4201A',
        'lead_azide_mass_kg':.000140,'PETN_mass_kg':.000100,'hemisphere_dimensions_m':None,'stand_height_m':None,
        'calibrated_Hexomax_EOS':None,'source_global_centre_m':None,
        'horizontal_projection_constraint':{'local_x_m':-.47,'local_y_m':0.,'local_z_m':None,
            'basis':'Figure4 d=27cm spans from the upstream cylinder foot to the charge projection; add the0.20m cylinder radius. This is a plan-view constraint, not a measured charge-centre height.'},
        'note':'Primary source energy equivalency1.2 is not an EOS or authorization to replace Hexomax by TNT/C4.'},
    'sensors':sensors,'mesh_geometry_checks':{'closed_manifold_edge_multiplicity':2,'triangles':len(triangles),
        'axis_length_m':length,'radius_m':radius,'angular_facet_step_deg':180/n,
        'maximum_curved_facet_chord_sagitta_m':radius*(1-math.cos(math.pi/(2*n))),
        'signed_STL_volume_m3':volume,'analytic_half_cylinder_volume_m3':analytic,
        'relative_geometric_faceting_volume_error':(volume-analytic)/analytic,
        'scope':'Geometry representation diagnostics, not a frozen scientific pressure tolerance or a CFD mesh.'},
    'files':[proof(stl),proof(csvpath)],'visual_digitization_review_repeated':False,
    'remaining':['Global source-to-obstacle frame and source stand/shape dimensions.','Same-test Hexomax EOS/density and initial energy basis.',
        'Same-test ambient pressure and aggregation/uncertainty interpretation of the Figure16 repeated-test markers.','Curved-wall sampling extraction and complete numerical sensitivity checks.']}
dump(out/'geometry-and-sensor-evidence.json',manifest)
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
fig=plt.figure(figsize=(12,5));section=fig.add_subplot(121);ax=fig.add_subplot(122,projection='3d')
arc=[point(i,0) for i in range(n+1)]
section.fill([p[0] for p in arc],[p[2] for p in arc],color='#dae8f1',edgecolor='#385a6f')
for s in sensors:
    x,_,z=s['position_relative_axis_m'];nx,_,nz=s['outward_normal_toward_fluid']
    section.plot(x,z,'o',color='#be4a30');section.arrow(x,z,nx*.035,nz*.035,width=.0015,head_width=.009,color='#be4a30',length_includes_head=True)
    section.text(x+nx*.065,z+nz*.065,s['paper_sensor_id']+' / '+str(s['angle_deg'])+' deg',ha='center',va='center',fontsize=9)
section.set(xlim=(-.32,.32),ylim=(-.03,.30),xlabel='relative x (m)',ylabel='z (m)',title='Central row: curved-wall flush sensors')
section.set_aspect('equal');section.grid(alpha=.2)
ax.add_collection3d(Poly3DCollection([[a,b,c] for a,b,c,_ in triangles],facecolor='#91b8ce',alpha=.35,edgecolor='none'))
for s in sensors:
    x,y,z=s['position_relative_axis_m'];nx,ny,nz=s['outward_normal_toward_fluid'];ax.scatter([x],[y],[z],color='#be4a30');ax.quiver(x,y,z,nx*.05,ny*.05,nz*.05,color='#be4a30')
ax.set(xlim=(-.3,.3),ylim=(-.85,.85),zlim=(0,.3),xlabel='local x (m)',ylabel='axis y (m)',zlabel='z (m)',title='Closed relative obstacle surface / length 1.60 m')
ax.set_box_aspect((.6,1.7,.3));ax.view_init(25,-55)
fig.suptitle('A02 relative geometry only / source height, material model and full Gold pending',fontsize=11)
fig.tight_layout();fig.savefig(out/'relative_geometry_preview.png',dpi=160);plt.close(fig)
manifest['files'].append(proof(out/'relative_geometry_preview.png'));dump(out/'geometry-and-sensor-evidence.json',manifest)
print(json.dumps({'triangles':len(triangles),'closed_manifold':True,'volume_m3':volume,'relative_faceting_error':(volume-analytic)/analytic,'sensor_ids':[s['paper_sensor_id'] for s in sensors],'full_Gold':False}))
