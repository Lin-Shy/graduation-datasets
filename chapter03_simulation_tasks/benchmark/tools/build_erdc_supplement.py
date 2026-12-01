"""Independent original-condition ERDC diagnostic, never a B07 variant Gold."""
import argparse, csv, hashlib, json, math, shutil, tarfile
from pathlib import Path

B=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--revision',choices=['v1','v2','v3-products'],default='v1');args=parser.parse_args()
P=B/('supplementary_simulations/20261105/ERDC-SL99-5-0p11kg-'+args.revision)
assert not P.exists(),'Existing input package refused'
case=P/'case'
shutil.copytree(B/'references/construction/20261022-b07-recovery/B07-parent',case)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,text): (case/name).write_text(text,encoding='utf8')
def change(name,old,new):
    f=case/name;s=f.read_text();assert old in s,(name,old);f.write_text(s.replace(old,new))

for name in ['p','rho.air','rho.c4','T','alpha.c4','U']:
    f=case/'0'/name;s=f.read_text()
    if name=='p':s=s.replace('outlet { type zeroGradient; }','outlet { type pressureWaveTransmissive; fieldInf 100000; lInf 1; value uniform 100000; }')
    elif name=='U':s=s.replace('outlet { type zeroGradient; }','outlet { type pressureInletOutletVelocity; value uniform (0 0 0); }')
    elif name=='T':
        import re
        s=re.sub(r'internalField\s+uniform\s+[^;]+;',f'internalField uniform {100000/(.4*718*1.225):.15g};',s)
    f.write_text(s)
change('constant/phaseProperties','vDet       9000;','vDet       8193;')
if args.revision=='v3-products':
    f=case/'constant/phaseProperties';old=f.read_text();air=old[old.index('\nair\n{'):]
    f.write_text('''FoamFile { version 2.0; format ascii; class dictionary; object phaseProperties; }
phases (c4 air); radiationModel none;
c4 { type basic;
 thermoType { transport const; thermo eConst; equationOfState JWL; }
 equationOfState { rho0 1601; A 609.77e9; B 12.95e9; R1 4.5; R2 1.4; omega 0.25; e0 0; }
 specie { molWeight 55; } transport { mu 0; Pr 1; }
 thermodynamics { Cv 1400; Hf 0; }
 residualRho 1e-6; residualAlpha 1e-10;
}
'''+air)
write('system/fvSchemes','''FoamFile { version 2.0; format ascii; class dictionary; object fvSchemes; }
fluxScheme HLL;
ddtSchemes { default Euler; timeIntegrator Euler; }
gradSchemes { default cellLimited leastSquares 1; }
divSchemes { default none; div(alphaRhoPhi.c4,lambda.c4) Gauss upwind; }
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; reconstruct(alpha) upwind; reconstruct(rho) upwind;
 reconstruct(U) upwind; reconstruct(e) upwind; reconstruct(p) upwind;
 reconstruct(speedOfSound) upwind; reconstruct(lambda.c4) upwind; }
snGradSchemes { default corrected; }
''')
write('system/decomposeParDict','''FoamFile { version 2.0; format ascii; class dictionary; object decomposeParDict; }
numberOfSubdomains 4; method simple; simpleCoeffs { n (2 2 1); delta 0.001; }
''')
names=['AB-1','AB-2','AB-3','AB-5','AB-10','AB-11']
allrows=list(csv.DictReader((B/'references/experiments/joachim-1999/tables3-5_0.11kg.csv').open(encoding='utf8')))
rows=[r for r in allrows if r['gauge'] in names]
assert len(rows)==18 and all(float(r['peak_pa'])>0 for r in rows)
sensors=[]
for name in names:
    r=next(r for r in rows if r['gauge']==name)
    # The native one-angular-cell wall is faceted; report nominal and actual point.
    x=float(r['x_from_rear_wall_m']);radius=float(r['radial_distance_m'])
    y=radius if x==0 else radius*math.cos(math.radians(5))
    sensors.append({'sensor_id':name,'nominal_position_m':[x,radius,0],
                    'native_wall_position_m':[x,y,0],'measurement':'flush_wall_static_pressure'})
functions='\n'.join(f'''{r['sensor_id']}
 {{ type patchProbes; libs ("libsampling.so"); patchName walls; fields (p);
 probeLocations (({' '.join(map(str,r['native_wall_position_m']))}));
 fixedLocations true; interpolationScheme cell; writeControl timeStep; writeInterval 1; }}''' for r in sensors)
write('system/controlDict',f'''FoamFile {{ version 2.0; format ascii; class dictionary; object controlDict; }}
application blastFoam;
startFrom startTime; startTime 0; stopAt endTime; endTime 0.54;
deltaT 1e-8; adjustTimeStep yes; maxCo 0.15; maxDeltaT 1e-5;
writeControl adjustableRunTime; writeInterval 0.05; purgeWrite 0;
writeFormat binary; writePrecision 12; writeCompression off;
timeFormat general; timePrecision 14; runTimeModifiable false;
functions {{ {functions} }}
''')
# setFields is replaced after the actual mesh is read, with bounded conservative
# fractions. A placeholder must never be used to start the solver.
write('system/setFieldsDict','FoamFile { version 2.0; format ascii; class dictionary; object setFieldsDict; }\ndefaultFieldValues (volScalarFieldValue alpha.c4 0); regions ();\n')
(P/'sources').mkdir()
for src in [B/'sources/downloaded/joachim-1999-ADA367244.pdf',
            B/'references/experiments/joachim-1999/tables3-5_0.11kg.csv',
            B/'references/experiments/joachim-1999/primary_source_verification.json']:
    shutil.copyfile(src,P/'sources'/src.name)
for name in ['initialize_erdc_source.py','run_reference_supplement.py','score_reference_supplement.py']:
    shutil.copyfile(B/'tools'/name,P/name)
shutil.copyfile(B/'evaluator/foam_mesh.py',P/'foam_mesh_snapshot.py')
shutil.copyfile(Path(__file__),P/Path(__file__).name)
(P/'start.sh').write_text('#!/bin/bash\nsource /data/OpenFOAM/OpenFOAM-9/etc/bashrc\nsource /data/OpenFOAM/blastfoam/etc/bashrc\nset -e\ncd "$(dirname "$0")"\nexec /data/miniconda3/bin/python3 run_reference_supplement.py --package "$PWD"\n',encoding='utf8',newline='\n')
spec={'case_id':P.name,'task_id':'ERDC-SL99-5-0p11kg','date':'2026-11-05',
 'identity':'original_ERDC_small_scale_condition_independent_diagnostic_not_B07_variant',
 'authority':'active user goal: complete all cases with independent APE/MAPE reference values',
 'comparison':{'window_s':[0,.54],'pressure_baseline_Pa':100000,'required_sensors':names,
    'feature':'maximum_native_wall_static_gauge_pressure_over_full_window',
    'reference_rows':rows,'repeat_policy':'report each trial separately and all18 APEs; pooledMAPE denominator18; no best repeat selection',
    'excluded_before_run':{'AB-4':'absent published table','AB-6/AB-8':'baffled probe cavity not modelled','AB-7/AB-9':'total pressure at probe front, not static','AB-12/13/15/17':'external ground gauges outside this internal-domain case'},
    'arrival':'not scored; breakwire relative to initiation and threshold definition require audit'},
 'sensors':sensors,'source':{'mass_kg':.11,'density_kg_m3':1601,'centre_m':[.9,0,0],
    'radius_m':(.11/1601*3/(4*math.pi))**(1/3),'reported_rounded_diameter_m':.051,
    'vDet_m_s':8193,'E0_J_m3':9e9,'JWL':{'A_Pa':609.77e9,'B_Pa':12.95e9,'R1':4.5,'R2':1.4,'omega':.25},
    'caloric_model':'upstream C4 template CvReactants815/products1400; reactant Murnaghan K0=0; not measured for these shots'},
 'geometry':{'chamber_length_m':1.8,'chamber_radius_m':.254,'vent_length_m':4,'vent_radius_m':.182,'angular_wedge_degrees':10,'actual_native_faceting_reported':True},
 'initial_air':{'p_Pa':100000,'rho_kg_m3':1.225,'gamma':1.4,'Cv_J_kgK':718,'T_K':100000/(.4*718*1.225)},
 'numerics':{'flux':'HLL','reconstruction':'first_order_upwind','timeIntegrator':'Euler','activation_advection':'Gauss upwind','maxCo':.15,'selection_basis':'bounded first-order existing options; no reference peak or APE used to choose configuration'},
 'runtime':{'mpi_ranks':4,'wall_budget_s':86400,'memory_limit_GiB':3,'CPU_quota_percent':400,'minimum_free_disk_GiB':6},
 'limitations':['Experimental exact material/caloric constants and ambient pressure not reported in adopted excerpt; current standard C4/100kPa is explicit modeling assumption, not exact experimental equivalence.',
  'Radius derives from nominal mass and model density; differs from rounded51mm diameter. No cap energy added without evidence.',
  'Internal domain has nonreflecting idealized exit; external ground/pipe termination feedback and rigid wall approximation need separate audit.',
  'Full .54s native window is required even if early peaks appear converged; no partial-window official MAPE.',
  'No convergence, full energy/flux conservation or scientific admission claimed from normal termination.'],
 'model_match_approved':False,'Gold_approved':False,
 'execution_revision':None if args.revision=='v1' else {'previous':'ERDC-SL99-5-0p11kg-v1','reason':'patchProbes requires patchName, not patches; previous native IO error before first time step','physical_inputs_and_numerical_choices_unchanged':True,'launcher_change':'errexit after environment setup'},
 'input_files':[{'path':f.relative_to(case).as_posix(),'sha256':digest(f)} for f in sorted(case.rglob('*')) if f.is_file()],
 'package_code':[{'path':f.name,'sha256':digest(f)} for f in sorted(P.glob('*.py'))],
 'source_files':[{'path':f.relative_to(P).as_posix(),'sha256':digest(f)} for f in sorted((P/'sources').iterdir())],
 'design_files':[{'path':str(f),'sha256':digest(f)} for f in [B.parents[2]/'graduation-thesis-materials/graduation-research/README.md']]}
if args.revision=='v3-products':
    spec['source_model']='instantaneous_products'
    spec['source']['energy_convention']='E0 is total JWL product internal energy per initial explosive volume; no activation source or additional chemical energy is injected'
    spec['source']['caloric_model']='basic JWL products Cv1400, explicit e/T/p consistent at initialization; no reactants or activation transport'
    spec['execution_revision']={'previous':'ERDC-SL99-5-0p11kg-v2','reason':'native nonpositive mixture temperature during programmed burn, before measurable wave arrivals',
       'change':'independent physical approximation: fully detonated JWL products at t=0 with explicit energy, temperature and EOS pressure; no solver source changes',
       'not_an_exact_reproduction_of_programmed_burn':True,'selection_before_any_APE':True}
    spec['limitations'].insert(0,'Instantaneous detonation is a distinct approximation: replaces the finite ~3.1us radial burn with products at t=0, E0 is total product energy rather than heat added to reactants. No equality of these model variants or scientific admission is asserted.')
(P/'specification.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
with tarfile.open(P.with_suffix('.tar.gz'),'w:gz') as t:t.add(P,arcname=P.name)
print(P)
