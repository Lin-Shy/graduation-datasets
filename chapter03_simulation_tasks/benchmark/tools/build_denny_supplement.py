"""Full-source independent400g corner diagnostic, distinct from Denny remapped CFD."""
import datetime,hashlib,json,math,shutil,sys,tarfile
from pathlib import Path
B=Path(__file__).resolve().parents[1];sys.path.insert(0,str(B))
try:from cartesian_supplement_mesh import build,header,vec
except ImportError:from tools.cartesian_supplement_mesh import build,header,vec
P=B/'supplementary_simulations/20261105/Denny2022-Corner400g-v1-fullsource-products'
R=B/'case_reviews/Denny2022-Corner400g'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def main():
 assert not P.exists(),'Existing input version refused'
 case=P/'case'
 for folder in ['0','constant','system']:(case/folder).mkdir(parents=True)
 ref=json.loads((R/'reference_packet.json').read_text(encoding='utf8'));rho=1630.;mass=.4;centre=[1.7,.5,1.35];radius=(3*mass/(4*math.pi*rho))**(1/3)
 axes=[[-2,0,.35,.7,1.2,1.64,1.66,1.68,1.7,1.72,1.74,1.76,2.5,4.7,7],
       [-2,0,.35,.44,.46,.48,.5,.52,.54,.56,1,1.5,2,2.5,3,5,7.5],
       [0,.5,1.2,1.29,1.31,1.33,1.35,1.37,1.39,1.41,1.5,2.7,5.5]]
 counts=[]
 for q,axis in enumerate(axes):
  ns=[]
  for lo,hi in zip(axis,axis[1:]):
   mid=(lo+hi)/2;near=abs(mid-centre[q])<.061
   fine=(0<=mid<=2.5)if q==0 else(0<=mid<=3)if q==1 else(0<=mid<=2.7)
   spacing=.005 if near else(.04 if q<2 else .08)if fine else .25
   ns.append(max(1,math.ceil(round((hi-lo)/spacing,10))))
  counts.append(ns)
 solids=[([.7,1,0],[4.7,5,2.7])]
 mesh=build(case,axes,counts,solids,centre,radius,mass,rho,'tnt');assert mesh['cells']<1500000
 old=B/'supplementary_simulations/20261105/ERDC-SL99-5-0p11kg-v3-products/case'
 for name in ['constant/dynamicMeshDict','system/fvSolution']:shutil.copy2(old/name,case/name)
 (case/'system/fvSchemes').write_text((old/'system/fvSchemes').read_text().replace('c4','tnt').replace('fluxScheme HLL;','fluxScheme HLLC;'))
 j=ref['published_conditions']['JWL'];p0=101330.;ra=1.225;cva=718.;temperature=p0/(.4*cva*ra)
 (case/'constant/phaseProperties').write_text(header('phaseProperties')+'''phases (tnt air); radiationModel none;
tnt { type basic;
 thermoType { transport const; thermo eConst; equationOfState JWL; }
 equationOfState { rho0 1630; A 373.77e9; B 3.7471e9; R1 4.15; R2 0.9; omega 0.35; e0 0; }
 specie { molWeight 55; } transport { mu 0; Pr 1; } thermodynamics { Cv 1000; Hf 0; }
 residualRho 1e-6; residualAlpha 1e-10;
}
air { type basic; thermoType { transport const; thermo eConst; equationOfState idealGas; }
 equationOfState { gamma 1.4; } specie { molWeight 28.97; }
 transport { mu 0; Pr 1; } thermodynamics { Cv 718; Hf 0; }
 residualRho 1e-6; residualAlpha 1e-10;
}
''')
 for field,dim,value,kind in [('p','[1 -1 -2 0 0 0 0]',str(p0),'volScalarField'),('T','[0 0 0 1 0 0 0]',format(temperature,'.15g'),'volScalarField'),('rho.air','[1 -3 0 0 0 0 0]',str(ra),'volScalarField'),('rho.tnt','[1 -3 0 0 0 0 0]',str(rho),'volScalarField'),('alpha.tnt','[0 0 0 0 0 0 0]','0','volScalarField'),('U','[0 1 -1 0 0 0 0]','(0 0 0)','volVectorField')]:
  text=header(field,kind)+f'dimensions {dim};\ninternalField uniform {value};\nboundaryField {{\n'
  for patch in mesh['patches']:
   bc='type zeroGradient;'
   if field=='U':bc='type pressureInletOutletVelocity; value uniform (0 0 0);'if patch=='outlet'else'type slip;'
   if field=='p'and patch=='outlet':bc=f'type pressureWaveTransmissive; value uniform {p0};'
   text+=patch+' { '+bc+' }\n'
  (case/'0'/field).write_text(text+'}\n')
 sensors=[{'sensor_id':r['sensor_id'],'position_m':r['coordinate_m'],'measurement':'published static overpressure, point sampling'}for r in ref['rows']]
 funcs='\n'.join(f'{s["sensor_id"]} {{ type probes; libs ("libsampling.so"); fields (p); probeLocations ({vec(s["position_m"])}); fixedLocations true; interpolationScheme cellPoint; writeControl timeStep; writeInterval 1; }}'for s in sensors)
 (case/'system/controlDict').write_text(header('controlDict')+'application blastFoam; startFrom startTime; startTime 0; stopAt endTime; endTime 0.01;\ndeltaT 1e-8; adjustTimeStep yes; maxCo 0.15; maxDeltaT 1e-5;\nwriteControl adjustableRunTime; writeInterval 0.002; purgeWrite 0; writeFormat binary; writePrecision 12; writeCompression off; timePrecision 14; runTimeModifiable false;\nfunctions {\n'+funcs+'\n}\n')
 (case/'system/decomposeParDict').write_text(header('decomposeParDict')+'numberOfSubdomains 4; method scotch;\n')
 rr=[]
 for group,key in [('experimental_means4','published_experimental_mean_Pa'),('published_numerical4','published_model_peak_Pa')]:
  rr.extend({'trial':group,'gauge':r['sensor_id'],'peak_pa':str(r[key])}for r in ref['rows'])
 rr.extend({'trial':'experimental_repeats15','gauge':r['gauge'],'peak_pa':str(r['peak_Pa']),'source_trial':r['trial']}for r in ref['original_experimental_rows'])
 # Core scorer deliberately uses only trial/gauge/peak_pa; all raw trial IDs remain in specification.
 spec={'case_id':P.name,'task_id':'Denny2022-Corner400g','status':'built_not_dispatched',
  'identity':'independent full-domain spherical-TNT diagnostic with original experimental exterior dimensions; not exact Denny remap reproduction and not A04 replacement',
  'initializer':'cartesian_products','source_phase':'tnt',
  'source':{'mass_kg':mass,'density_kg_m3':rho,'radius_m':radius,'centre_m':centre,'products_Cv_J_kgK':1000.,'E0_J_m3':6e9,
   'JWL':{k:j[k]for k in ['A_Pa','B_Pa','R1','R2','omega']},'energy_convention':'E0 is total JWL product internal energy per initial explosive volume; no activation energy is added',
   'shape_identity':'sphere as in Denny numerical model; original experimental source was brick-shaped, this difference is not approved away'},
  'initial_air':{'p_Pa':p0,'rho_kg_m3':ra,'Cv_J_kgK':cva,'gamma':1.4,'EOS_consistent_T_K':temperature},
  'geometry':{'building_exterior_m':solids[0],'experimental_exterior_dimensions_m':[4,4,2.7],'experimental_slab_thickness_m':.2,
   'representation':'rigid exterior envelope; no structural dynamics or interior flow','numerical_domain_m':[[-2,-2,0],[7,7.5,5.5]],
   'paper_truncated_domain_m':ref['published_conditions']['domain_m'],'full_source_inside_fluid':True},
  'mesh':{**mesh,'domain_m':[[-2,-2,0],[7,7.5,5.5]],'source_spacing_m':.005,'near_horizontal_spacing_m':.04,'near_vertical_spacing_m':.08,'far_spacing_m':.25,'native_checkMesh':'pending','convergence_established':False},
  'comparison':{'required_sensors':[s['sensor_id']for s in sensors],'required_prediction_count':4,'sensors':sensors,'reference_rows':rr,
   'MAPE_groups':{'experimental_means4':4,'experimental_repeats15':15,'published_numerical4':4},'pooled_MAPE_defined':False,
   'reference':'Denny Table3 four means/numerical peaks and15 nonzero original day2/400g measurements; no best-trial selection',
   'pressure_baseline_Pa':p0,'window_s':[0,.01],'time_zero':'instantaneous fully detonated products initialization; no time shifting',
   'peak_method':'all-native-sample maximum over fixed10ms window','arrival_accuracy':'not scored: original1D-to3D clock offset unresolved',
   'MAPE_thresholds_percent':[15,30]},
  'runtime':{'mpi_ranks':4,'memory_budget_GiB':4,'wall_budget_s':86400,'minimum_free_disk_GiB':6},
  'predeclared_approximations':[
   'Full spherical400g source is inside an expanded open domain; no half-source mass or energy is silently presented as400g. Exterior corner dimensions4x4x2.7m come from original experimental Sec2.',
   'Sphere replaces the experimental brick, as in the published numerical paper. Original printed brick-dimension unit conflict is retained; no guessed brick dimensions or A04 substitution.',
   'Denny JWL A/B/R1/R2/omega are retained; rho1630 and E0=6GJ/m3 use independent primary Yeo/Tan Table1, not proof of Denny hidden defaults. Its B=3.747GPa is slightly different from Denny3.7471GPa, which is retained here.',
   'Product Cv1000 is a declared native caloric closure from upstream TNT template; it is not measured experimental TNT data or a Denny constant. No pressure error was used to choose it.',
   'Instantaneous products and expanded full3D domain replace the original1D detonation/0.5m remap and truncated3D mesh. No AUTODYN JWL-to-idealGas conversion or air remapping is implemented.',
   'Use stated paper p/rho/gamma to derive air energy, not the inconsistent literal2.068e5kJ/kg. Exact experiment weather is unknown.',
   'Rigid closed exterior envelope, no slab dynamics/interior flow/instrument mounts; unreported openings and exterior details remain model limitations.',
   '10ms window and all three reference groups are fixed before predictions; original numerical duration is7ms after remap, with unknown offset. No arrival-time score or history alignment is claimed.',
   'Mesh is independent and coarser than reported37.7M grid. Convergence, boundary independence and Gold/model matching are not approved. Experimental means4, raw repeats15 and numerical peaks4 are overlapping/distinct reference populations, never pooled.'],
  'model_match_approved':False,'Gold_approved':False,'human_admission_changed':False}
 (P/'sources').mkdir()
 for name in ['denny2022-20414196221136157.pdf','round3-gajewski.pdf','published_table2.csv']:
  shutil.copy2(R/'sources'/name,P/'sources'/name)
 shutil.copy2(R/'reference_packet.json',P/'sources/previous_reference_packet.json')
 native=B.parents[2]/'graduation-datasets/raw-corpus/blastfoam/blastFoam_tutorials/blastFoam/twoChargeDetonation/constant/phaseProperties'
 shutil.copy2(native,P/'sources/native_tnt_caloric_template.txt')
 save(P/'sources/TNT_supporting_primary_table.json',{'doi':'10.1177/20414196241252937','title':'Development of a fast-running method for prediction of blast propagation in partially confined spaces',
  'online_year':2024,'issue_year':2025,'PDF_page':7,'printed_page':12,'table':1,'primary_url':'https://journals.sagepub.com/doi/pdf/10.1177/20414196241252937',
  'checked_at_UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'primary_publisher_reader_verified':True,
  'TNT':{'rho0_kg_m3':1630,'E0_J_m3':6e9,'A_Pa':373.77e9,'B_Pa':3.747e9,'R1':4.15,'R2':.9,'omega':.35},
  'normal_local_pdf_download':'failed_connectivity_curl28; no PDF obtained, no restriction bypass attempted','scope':'supporting parameter family, not Denny exact defaults or its caloric closure'})
 for name in ['initialize_cartesian_products.py','run_reference_supplement.py','cartesian_supplement_mesh.py']:
  shutil.copy2(B/'tools'/name,P/name)
 shutil.copy2(B/'tools/score_reference_supplement.py',P/'score_reference_core_snapshot.py');shutil.copy2(B/'tools/score_grouped_reference_supplement.py',P/'score_reference_supplement.py')
 shutil.copy2(B/'tools/conservative_source.py',P/'conservative_source_snapshot.py');shutil.copy2(B/'evaluator/foam_fields.py',P/'foam_fields_snapshot.py');shutil.copy2(Path(__file__),P/Path(__file__).name)
 (P/'start.sh').write_text('#!/bin/bash\nsource /data/OpenFOAM/OpenFOAM-9/etc/bashrc\nsource /data/OpenFOAM/blastfoam/etc/bashrc\nset -e\ncd "$(dirname "$0")"\nexec /data/miniconda3/bin/python3 run_reference_supplement.py --package "$PWD"\n',newline='\n')
 spec['input_files']=[{'path':p.relative_to(case).as_posix(),'sha256':sha(p)}for p in sorted(case.rglob('*'))if p.is_file()]
 spec['package_code']=[{'path':p.name,'sha256':sha(p)}for p in sorted([*P.glob('*.py'),P/'start.sh'])]
 spec['source_files']=[{'path':p.relative_to(P).as_posix(),'sha256':sha(p)}for p in sorted((P/'sources').iterdir())]
 save(P/'specification.json',spec)
 with tarfile.open(P.with_suffix('.tar.gz'),'w:gz')as tar:tar.add(P,arcname=P.name)
 print(json.dumps({'package':str(P),'mesh':mesh,'fixed_reference_groups':spec['comparison']['MAPE_groups'],'source_mass_kg':mass,'dispatched':False}))
if __name__=='__main__':main()
