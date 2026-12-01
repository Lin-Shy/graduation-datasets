"""Beyer Test4 ground-gauge diagnostic: fixed references, declared geometry assumptions.

An independent original-condition task, never a B04/B10 Gold substitution.
"""
import argparse,csv,hashlib,itertools,json,math,shutil,sys,tarfile
from pathlib import Path
B=Path(__file__).resolve().parents[1];sys.path.insert(0,str(B))
from tools.conservative_source import sphere_fraction
P=B/'supplementary_simulations/20261105/Beyer1986-Test4-ground-v1-products'
R=B/'case_reviews/Beyer1986-Test4'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def vec(v):return '('+' '.join(format(x,'.15g') for x in v)+')'
def header(name,kind='dictionary'):return f'FoamFile {{ version 2.0; format ascii; class {kind}; object {name}; }}\n'

def main():
 assert not P.exists(),'Existing version refused'
 case=P/'case'
 for folder in ['0','constant','system']:(case/folder).mkdir(parents=True)
 rows=list(csv.DictReader((R/'sources/table5_test4_no_canopy.csv').open(encoding='utf8')))
 ground=[r for r in rows if float(r['height_m'])==0]
 assert len(ground)==9 and all(float(r['peak_pa'])>0 for r in ground)
 # Figure1/PDF10 places R at the rear face and r at the charge-facing face.
 # Source elevation and standoff are both one foot, Sec3.2/PDF5.
 thickness=.1397;standoff=.3048;centre=[-thickness-standoff,0,.3048]
 sensors=[]
 selected=rows if P.name.endswith('v2-all-sideon') else ground
 for row in selected:
  distance=float(row['range_m']);angle=math.radians(float(row['line_degrees_to_wall_normal']))
  x=distance*math.cos(angle)
  y=0 if row['gauge'].startswith('F') else thickness+standoff+distance*math.sin(angle)
  sensors.append({'sensor_id':row['gauge'],'position_m':[x,y,float(row['height_m'])],
   'range_from_rear_wall_along_gauge_line_m':distance,'type':'flush_ground_pressure' if float(row['height_m'])==0 else 'published_sideon_elevated_disk_baffle',
   'interpretation':'Fig4 line from charge; R measured along line starting at rear wall; front/back faces distinguished by Fig1'})
 if len(selected)==18:
  ambiguous=next(s for s in sensors if s['sensor_id']=='S8-2')
  sensors.append({**ambiguous,'sensor_id':'S8-2-figureheight','position_m':[ambiguous['position_m'][0],ambiguous['position_m'][1],1.3716],
   'height_interpretation':'Sec3.3 and Fig4 imply4.5ft; Table5 says2.25ft; both predeclared, no result-based selection'})
 # Rear faces aligned at x=0 is an explicit construction assumption, not a source fact.
 solids=[('A',[-.1397,-2.667,0],[0,2.667,.6858]),
         ('Bleft',[-.1524,-4.3688,0],[0,-2.667,.6858]),
         ('Bright',[-.1524,2.667,0],[0,4.3688,.6858])]
 axes=[[-4,-1,-.56,-.52,-.48,-.44,-.4,-.36,-.32,-.1524,-.1397,0,.3,.6858,1.3716,2.0574,2.7432,5.4864,9],
       [-8,-4.3688,-2.667,-.12,-.08,-.04,0,.04,.08,.12,2.667,4.3688,8],
       [0,.18,.22,.26,.30,.34,.38,.42,.6858,1.5,4,8]]
 counts=[]
 for q,axis in enumerate(axes):
  ns=[]
  for lo,hi in zip(axis,axis[1:]):
   mid=(lo+hi)/2
   near=(-.561<mid<-.319) if q==0 else abs(mid)<.121 if q==1 else .179<mid<.421
   spacing=.02 if near else (.6 if (abs(mid)>6 if q<2 else mid>2) else .16)
   ns.append(max(1,math.ceil(round((hi-lo)/spacing,10))))
  counts.append(ns)
 vertices=list(itertools.product(*axes));ids={v:i for i,v in enumerate(vertices)}
 shape=[len(a)-1 for a in axes]
 def solid(mid):
  return next((name for name,lo,hi in solids if all(a<v<b for v,a,b in zip(mid,lo,hi))),None)
 occupied={idx:solid([(axes[q][idx[q]]+axes[q][idx[q]+1])/2 for q in range(3)])for idx in itertools.product(*[range(n)for n in shape])}
 faces=[(0,-1,[0,4,7,3]),(0,1,[1,2,6,5]),(1,-1,[0,1,5,4]),(1,1,[3,7,6,2]),(2,-1,[0,3,2,1]),(2,1,[4,5,6,7])]
 boundary={'ground':[],'outlet':[],'wall':[]};blocks=[];cells=0
 for idx,name in occupied.items():
  if name:continue
  lo=[axes[q][idx[q]]for q in range(3)];hi=[axes[q][idx[q]+1]for q in range(3)]
  vv=[(lo[0],lo[1],lo[2]),(hi[0],lo[1],lo[2]),(hi[0],hi[1],lo[2]),(lo[0],hi[1],lo[2]),(lo[0],lo[1],hi[2]),(hi[0],lo[1],hi[2]),(hi[0],hi[1],hi[2]),(lo[0],hi[1],hi[2])]
  vi=[ids[v]for v in vv];nn=[counts[q][idx[q]]for q in range(3)];cells+=math.prod(nn)
  blocks.append('hex ('+' '.join(map(str,vi))+') ('+' '.join(map(str,nn))+') simpleGrading (1 1 1)')
  for q,d,face in faces:
   adj=list(idx);adj[q]+=d;adj=tuple(adj)
   if not 0<=adj[q]<shape[q]:patch='ground' if q==2 and d==-1 else 'outlet'
   elif occupied[adj]:patch='wall'
   else:continue
   boundary[patch].append('('+' '.join(str(vi[v])for v in face)+')')
 mesh=header('blockMeshDict')+'convertToMeters 1;\nvertices (\n'+'\n'.join(vec(v)for v in vertices)+'\n);\nblocks (\n'+'\n'.join(blocks)+'\n);\nedges ();\nboundary (\n'
 for name,ff in boundary.items():mesh+=name+' { type '+('patch' if name=='outlet' else 'wall')+'; faces (\n'+'\n'.join(ff)+'\n); }\n'
 (case/'system/blockMeshDict').write_text(mesh+');\nmergePatchPairs ();\n')
 expanded=[]
 for q,axis in enumerate(axes):
  expanded.append([axis[j]+(axis[j+1]-axis[j])*i/n for j,n in enumerate(counts[q]) for i in range(n)]+[axis[-1]])
 rho=1601.;mass=3.62873896;radius=(3*mass/(4*math.pi*rho))**(1/3)
 nearby=[[(a,b)for a,b in zip(axis,axis[1:])if b>centre[q]-radius and a<centre[q]+radius]for q,axis in enumerate(expanded)]
 source=[]
 for xyz in itertools.product(*nearby):
  lo=[x[0]for x in xyz];hi=[x[1]for x in xyz];alpha=sphere_fraction(lo,hi,centre,radius)
  if alpha:source.append([lo,hi,alpha,math.prod(b-a for a,b in xyz)])
 target=mass/rho;initial=math.fsum(r[2]*r[3]for r in source);delta=target-initial
 capacity=math.fsum((1-r[2]if delta>0 else r[2])*r[3]for r in source if r[2]<1)
 assert capacity>=abs(delta)
 for row in source:
  if row[2]<1:row[2]+=delta*(1-row[2]if delta>0 else row[2])/capacity
  assert 0<=row[2]<=1
 actual=math.fsum(r[2]*r[3]*rho for r in source);assert math.isclose(actual,mass,rel_tol=1e-12)
 regions=[]
 for lo,hi,alpha,v in source:
  aa=[a+(b-a)*1e-6 for a,b in zip(lo,hi)];bb=[b-(b-a)*1e-6 for a,b in zip(lo,hi)]
  regions.append('boxToCell { box '+vec(aa)+' '+vec(bb)+f'; fieldValues (volScalarFieldValue alpha.c4 {alpha:.17g}); }}')
 (case/'system/setFieldsDict').write_text(header('setFieldsDict')+'defaultFieldValues (volScalarFieldValue alpha.c4 0); regions (\n'+'\n'.join(regions)+'\n);\n')
 old=B/'supplementary_simulations/20261105/ERDC-SL99-5-0p11kg-v3-products/case'
 for name in ['constant/phaseProperties','constant/dynamicMeshDict','system/fvSolution']:
  shutil.copy2(old/name,case/name)
 (case/'system/fvSchemes').write_text((old/'system/fvSchemes').read_text().replace('fluxScheme HLL;','fluxScheme HLLC;'))
 p0=101325.;rhoair=1.225;temperature=p0/(.4*718*rhoair)
 for field,dim,value,kind in [('p','[1 -1 -2 0 0 0 0]',str(p0),'volScalarField'),('T','[0 0 0 1 0 0 0]',format(temperature,'.15g'),'volScalarField'),('rho.air','[1 -3 0 0 0 0 0]',str(rhoair),'volScalarField'),('rho.c4','[1 -3 0 0 0 0 0]',str(rho),'volScalarField'),('alpha.c4','[0 0 0 0 0 0 0]','0','volScalarField'),('U','[0 1 -1 0 0 0 0]','(0 0 0)','volVectorField')]:
  text=header(field,kind)+f'dimensions {dim};\ninternalField uniform {value};\nboundaryField {{\n'
  for patch in boundary:
   bc='type zeroGradient;'
   if field=='U':bc='type pressureInletOutletVelocity; value uniform (0 0 0);'if patch=='outlet'else 'type slip;'
   if field=='p' and patch=='outlet':bc=f'type pressureWaveTransmissive; value uniform {p0};'
   text+=patch+' { '+bc+' }\n'
  (case/'0'/field).write_text(text+'}\n')
 funcs='\n'.join(f'{s["sensor_id"]} {{ type '+('patchProbes; patchName ground;' if s['position_m'][2]==0 else 'probes;')+f' libs ("libsampling.so"); fields (p); probeLocations ({vec(s["position_m"])}); fixedLocations true; interpolationScheme '+('cell' if s['position_m'][2]==0 else 'cellPoint')+'; writeControl timeStep; writeInterval 1; }'for s in sensors)
 (case/'system/controlDict').write_text(header('controlDict')+'application blastFoam; startFrom startTime; startTime 0; stopAt endTime; endTime 0.06;\ndeltaT 1e-8; adjustTimeStep yes; maxCo 0.15; maxDeltaT 1e-5;\nwriteControl adjustableRunTime; writeInterval 0.005; purgeWrite 0; writeFormat binary; writePrecision 12; writeCompression off; timePrecision 14; runTimeModifiable false;\nfunctions {\n'+funcs+'\n}\n')
 (case/'system/decomposeParDict').write_text(header('decomposeParDict')+'numberOfSubdomains 4; method scotch;\n')
 (P/'sources').mkdir()
 for name in ['beyer-1986-ADP005331.pdf','table5_test4_no_canopy.csv','beyer-geometry-13.png','beyer-geometry-14.png']:
  shutil.copy2(R/'sources'/name,P/'sources'/name)
 spec={'case_id':P.name,'task_id':'Beyer1986-Test4-ground','status':'built_not_dispatched',
 'identity':'independent original-condition ground-pressure diagnostic; does not replace B04/B10; no admission',
 'initializer':'cartesian_products','source_phase':'c4',
 'source':{'mass_kg':mass,'density_kg_m3':rho,'radius_m':radius,'centre_m':centre,'products_Cv_J_kgK':1400.,'E0_J_m3':9e9,
  'JWL':{'A_Pa':609.77e9,'B_Pa':12.95e9,'R1':4.5,'R2':1.4,'omega':.25},
  'energy_convention':'E0 is total JWL product internal energy per initial explosive volume; no activation energy is added',
  'local_conservative_mass_kg':actual,'source_cells':len(source)},
 'initial_air':{'p_Pa':p0,'rho_kg_m3':rhoair,'Cv_J_kgK':718.,'gamma':1.4,'EOS_consistent_T_K':temperature},
 'geometry':{'wall_rear_plane_x_m':0,'above_ground_plate_boxes_m':solids,'wall_height_m':.6858,'wall_length_m':8.7376,
  'front_face_at_charge_y0_m':-.1397,'charge_front_face_standoff_m':standoff,
  'rear_faces_coplanar_is_assumption':True,'subsurface_plates_not_in_fluid_domain':True},
 'mesh':{'cells':cells,'blocks':len(blocks),'domain_m':[[-4,-8,0],[9,8,8]],'source_target_spacing_m':.02,'near_spacing_m':.16,'far_spacing_m':.6,
  'native_checkMesh':'pending','convergence_established':False},
 'comparison':{'required_sensors':[s['sensor_id']for s in sensors],'sensors':sensors,
  'reference_rows':[{'trial':'4','gauge':r['gauge'],'peak_pa':r['peak_pa']}for r in ground],
  'reference':'Beyer1986 Table5 Test4; nine flush-ground nonzero peaks',
  'pressure_baseline_Pa':p0,'window_s':[0,.06],'time_zero':'independent fully detonated source initial state, not shifted to align arrivals',
  'arrival_time_accuracy':'not_scored: paper scalar arrival reference absent',
  'excluded_before_physical_predictions':[{'gauge':r['gauge'],'reason':'elevated disk-baffle measurement configuration needs separate pressure-definition/model matching'}for r in rows if float(r['height_m'])>0],
  'original_reference_rows_preserved':18,'original_nonzero_reference_rows_preserved':17,'MAPE_thresholds_percent':[15,30]},
 'runtime':{'mpi_ranks':4,'memory_budget_GiB':4,'wall_budget_s':86400,'minimum_free_disk_GiB':6},
 'predeclared_approximations':[
  'Rear faces of different-thickness above-ground plates are taken coplanar; original drawings do not fully resolve joint face alignment/straps. This remains a model-match limitation.',
  'Source is the reported spherical8lb C4, with standard native C4 JWL parameters; exact experimental material thermodynamics and weather are not published here.',
  'Instantaneous fully detonated JWL products at t0 replaces finite detonation transport; no source or installed library repair.',
  'Rigid inviscid wall and ground; subsurface plates do not occupy the above-ground fluid domain. No steel response or instrument mounts are modeled.',
  'Only nine flush-ground pressure references form the predeclared diagnostic; all18 original rows remain archived. Elevated gauges are not silently treated as matched static pressure.',
  '60ms evaluation window fixed before any predictions; covers nominal acoustic shortest and wall-end diffraction path scales, but does not prove entire experimental acquisition equivalence.',
  'Initial mesh/domain have no convergence or boundary-independence claim; nearest-face patchProbes sampling must be reported as a numerical approximation.'],
 'model_match_approved':False,'Gold_approved':False,'human_admission_changed':False}
 for name in ['initialize_cartesian_products.py','run_reference_supplement.py','score_reference_supplement.py']:
  shutil.copy2(B/'tools'/name,P/name)
 if len(selected)==18:
  shutil.copy2(P/'score_reference_supplement.py',P/'score_reference_core_snapshot.py')
  shutil.copy2(B/'tools/score_beyer_supplement.py',P/'score_reference_supplement.py')
  spec['task_id']='Beyer1986-Test4-all-sideon'
  spec['identity']='independent original-condition all-sideon diagnostic,19 predictions including unresolved S8-2 height alternatives; does not replace B04/B10'
  spec['comparison']['sensors']=sensors;spec['comparison']['required_sensors']=[s['sensor_id']for s in sensors]
  rr=[{'trial':'ground9','gauge':r['gauge'],'peak_pa':r['peak_pa']}for r in ground]
  for group in ['all17_table_height','all17_figure_height']:
   rr.extend({'trial':group,'gauge':'S8-2-figureheight' if group.endswith('figure_height') and r['gauge']=='S8-2' else r['gauge'],'peak_pa':r['peak_pa']}for r in rows if r['peak_pa'])
  spec['comparison'].update(reference_rows=rr,reference='Beyer1986 Table5 Test4 all17 side-on peak references; fixed9ground subset and two predeclared S8-2 height interpretations',
   excluded_before_physical_predictions=[],unique_nonzero_reference_count=17,required_prediction_count=19,
   pooled_MAPE_defined=False,MAPE_groups={'ground9':9,'all17_table_height':17,'all17_figure_height':17},
   interpretation_rule='Do not select a height by lower APE/MAPE; no combined mean across overlapping comparison groups')
  spec['predeclared_approximations']=[v for v in spec['predeclared_approximations'] if not v.startswith('Only nine')]
  spec['predeclared_approximations']+=['Table5 explicitly labels all peak values as side-on. Elevated disk-baffle instruments are represented by point static pressure, not by total/reflected pressure; mount perturbations are unmodeled.',
   'S8-2 table height2.25ft conflicts with prose/Fig4 implied4.5ft. Both heights are required predictions and both17-point MAPEs are reported, alongside9ground MAPE; no pooled mean or result-based height selection.',
   'S2-2 has no published peak; its prediction is still mandatory. There are19 required predictions,17 unique nonzero references and43 overlapping diagnostic comparisons, not43 independent experimental observations.']
 shutil.copy2(B/'evaluator/foam_fields.py',P/'foam_fields_snapshot.py')
 shutil.copy2(Path(__file__),P/Path(__file__).name)
 (P/'start.sh').write_text('#!/bin/bash\nsource /data/OpenFOAM/OpenFOAM-9/etc/bashrc\nsource /data/OpenFOAM/blastfoam/etc/bashrc\nset -e\ncd "$(dirname "$0")"\nexec /data/miniconda3/bin/python3 run_reference_supplement.py --package "$PWD"\n',newline='\n')
 spec['input_files']=[{'path':p.relative_to(case).as_posix(),'sha256':sha(p)}for p in sorted(case.rglob('*'))if p.is_file()]
 spec['package_code']=[{'path':p.name,'sha256':sha(p)}for p in sorted(P.glob('*.py'))]
 spec['source_files']=[{'path':p.relative_to(P).as_posix(),'sha256':sha(p)}for p in sorted((P/'sources').iterdir())]
 save(P/'specification.json',spec)
 with tarfile.open(P.with_suffix('.tar.gz'),'w:gz')as tar:tar.add(P,arcname=P.name)
 print(json.dumps({'package':str(P),'cells':cells,'blocks':len(blocks),'source_mass_kg':actual,'source_cells':len(source),'required_predictions':len(sensors),'fixed_APE_comparisons':len(spec['comparison']['reference_rows']),'dispatched':False}))

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--all-sideon',action='store_true');args=parser.parse_args()
 if args.all_sideon:P=P.with_name('Beyer1986-Test4-v2-all-sideon')
 main()
