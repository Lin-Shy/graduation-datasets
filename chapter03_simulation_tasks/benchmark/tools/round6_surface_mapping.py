"""Native geometry/sampling fixture; prescribed surface labels are NOT blast data."""
from pathlib import Path
import hashlib,json,math,re,shlex,shutil,subprocess,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from tools.build_gold_cases import header,structured_mesh
GROUP='20261027-surface-map-r6-v2';out=ROOT/'references/construction'/GROUP;out.mkdir(exist_ok=False)
case=out/'A05-surface-labels';(case/'system').mkdir(parents=True);(case/'constant').mkdir();(case/'0').mkdir()
t=load(ROOT/'tasks/A05/task.yaml')['agent_input']['target_conditions'];boxes=t['boxes'];sensors=t['sensors']
lo=[min(p['position_m'][q] for p in sensors)-1 for q in range(2)]+[0.]
hi=[max(p['position_m'][q] for p in sensors)+1 for q in range(2)]+[3.3]
axes=[]
for q in range(3):
    special=sorted(set([lo[q],hi[q]]+[b[k][q] for b in boxes for k in ('min_m','max_m')]))
    axis=[]
    for a,b in zip(special,special[1:]):
        n=math.ceil((b-a)/.575);axis.extend(a+(b-a)*i/n for i in range(n))
    axes.append(axis+[special[-1]])
def solid(x,y,z):return any(all(a<d<b for a,d,b in zip(box['min_m'],(x,y,z),box['max_m'])) for box in boxes)
mesh,report=structured_mesh(axes,solid,True)
verts=[(x,y,z) for z in axes[2] for y in axes[1] for x in axes[0]]
old=re.search(r'walls \{ type wall; faces \(\n(.*?)\); \}',mesh,re.S)
patches={};surface_map={}
for face in re.findall(r'\(([^()]*)\)',old[1]):
    indices=list(map(int,face.split()));centre=[sum(verts[i][q] for i in indices)/4 for q in range(3)]
    if abs(centre[2])<1e-12:name='ground'
    else:
        matches=[]
        for box in boxes:
            for q in range(3):
                for side,k in enumerate(('min_m','max_m')):
                    if abs(centre[q]-box[k][q])<1e-10 and all(box['min_m'][j]-1e-10<=centre[j]<=box['max_m'][j]+1e-10 for j in range(3)):
                        name=box['id']+'_'+('xyz'[q])+('plus' if side else 'minus');matches.append(name)
        if len(matches)!=1:raise ValueError('nonunique_native_wall_face')
        name=matches[0]
    patches.setdefault(name,[]).append('('+face+')')
new='\n'.join(name+' { type wall; faces (\n'+'\n'.join(faces)+'); }' for name,faces in sorted(patches.items()))
mesh=mesh[:old.start()]+new+mesh[old.end():];(case/'system/blockMeshDict').write_text(mesh)
values={name:120000.+i*1000 for i,name in enumerate(sorted(patches))};values['outlet']=99000.
surfaces=load(ROOT/'references/construction/20261025-a05-geometry/geometry-and-sensor-evidence.json')['sensors']
functions=[];expected=[]
for s,m in zip(sensors,surfaces):
    if s['sensor_id']!=m['sensor_id']:raise ValueError('sensor_order')
    if m['surface']=='ground':patch='ground'
    else:
        box,face=m['surface'].split(':');patch=box+'_'+face[0]+('plus' if face[1]=='+' else 'minus')
    point=' '.join(map(str,s['position_m']));sid=s['sensor_id']
    functions.append(sid+' { type patchProbes; libs ("libsampling.so"); patchName '+patch+'; fields (p); probeLocations (('+point+')); writeControl timeStep; writeInterval 1; }')
    expected.append({**m,'patch':patch,'prescribed_label_pressure_Pa':values[patch]})
control=header('controlDict')+'application postProcess; startFrom startTime; startTime 0; endTime 0; deltaT 1; writeControl timeStep; writeInterval 1; functions {\n'+'\n'.join(functions)+'\n}\n'
(case/'system/controlDict').write_text(control)
for n in ('fvSchemes','fvSolution'):shutil.copyfile(ROOT/'references/construction/20261022-fixed-b02/B02-1/system'/n,case/'system'/n)
p=header('p','volScalarField')+'dimensions [1 -1 -2 0 0 0 0]; internalField uniform 101298; boundaryField {\n'
for name,value in values.items():p+=name+' { type fixedValue; value uniform '+str(value)+'; }\n'
(case/'0/p').write_text(p+'}\n')
shutil.copyfile(ROOT/'references/construction/20261025-a02-relative-geometry/hemicylinder_relative_frame.stl',out/'A02-hemicylinder.stl')
shutil.copyfile(ROOT/'references/construction/20261025-a05-geometry/four_cubes.stl',out/'A05-four-cubes.stl')
manifest={'kind':'Native geometry and instrument-to-patch mapping fixture, not flow, experimental data, or Gold',
    'source_evidence':[{'path':str(p.relative_to(ROOT)).replace('\\','/'),'sha256':sha256(p)} for p in [ROOT/'references/construction/20261025-a05-geometry/geometry-and-sensor-evidence.json',ROOT/'references/construction/20261025-a02-relative-geometry/geometry-and-sensor-evidence.json']],
    'sensors':expected,'geometry_mesh':report,'fixture_domain_m':[lo,hi],'domain_scope':'Author-chosen sampling fixture enclosure, not an experiment CFD domain',
    'input_files':[{'path':p.relative_to(out).as_posix(),'sha256':sha256(p)} for p in sorted(out.rglob('*')) if p.is_file()],
    'arbitrary_sensor_displacement_m':0,'temperature_or_material_model':'none','full_blast_solver_executed':False}
dump(out/'fixture-build.json',manifest)
archive=out.with_name(GROUP+'-input.tar.gz')
with tarfile.open(archive,'w:gz') as tar:
    for p in out.iterdir():tar.add(p,arcname=p.name)
remote='/home/agent/principia/benchmark-build/continuation-'+GROUP
code=r'''from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,resource,subprocess,sys,tarfile
r=Path(sys.argv[1]);r.mkdir(exist_ok=False)
with tarfile.open(fileobj=sys.stdin.buffer,mode='r|gz') as t:
 for m in t:
  if Path(m.name).is_absolute() or '..' in Path(m.name).parts or not(m.isfile() or m.isdir()):raise ValueError('unsafe_fixture')
  t.extract(m,r,filter='data')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
build=json.loads((r/'fixture-build.json').read_text())
for f in build['input_files']:
 if digest(r/f['path'])!=f['sha256']:raise ValueError('fixture_input_hash')
def limits():
 resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3));resource.setrlimit(resource.RLIMIT_CPU,(180,190));resource.setrlimit(resource.RLIMIT_FSIZE,(128*1024**2,128*1024**2))
commands=[(r,['surfaceCheck','A02-hemicylinder.stl'],'A02-surfaceCheck'),(r,['surfaceCheck','A05-four-cubes.stl'],'A05-surfaceCheck'),(r/'A05-surface-labels',['blockMesh'],'blockMesh'),(r/'A05-surface-labels',['checkMesh'],'checkMesh'),(r/'A05-surface-labels',['postProcess','-time','0','-fields','(p)'],'patchProbes')]
receipt={'uid':os.getuid(),'started_utc':datetime.now(timezone.utc).isoformat(),'build_sha256':digest(r/'fixture-build.json'),'commands':[],'not_gold':True}
for cwd,argv,label in commands:
 command=['/bin/bash','-c','source /data/OpenFOAM/OpenFOAM-9/etc/bashrc; source /data/OpenFOAM/blastfoam/etc/bashrc; exec "$@"','fixture',*argv]
 with (r/('log.'+label)).open('wb') as f:
  p=subprocess.run(command,cwd=cwd,stdout=f,stderr=subprocess.STDOUT,timeout=240,preexec_fn=limits,env={**os.environ,'OMP_NUM_THREADS':'1'})
 receipt['commands'].append({'argv':argv,'exit_code':p.returncode,'log':'log.'+label,'sha256':digest(r/('log.'+label))})
 if p.returncode:break
receipt['completed_utc']=datetime.now(timezone.utc).isoformat();receipt['files']=[{'path':p.relative_to(r).as_posix(),'sha256':digest(p)} for p in sorted(r.rglob('*')) if p.is_file()]
(r/'fixture-run.json').write_text(json.dumps(receipt,indent=2)+'\n')
with tarfile.open(r/'fixture-output.tar.gz','w:gz') as t:
 for p in r.iterdir():
  if p.name!='fixture-output.tar.gz':t.add(p,arcname=p.name)
print(json.dumps(receipt['commands']))
'''
(out/'remote-fixture-runner.py').write_text(code,encoding='utf8')
r=subprocess.run(['ssh','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',code,remote])],input=archive.read_bytes(),capture_output=True,timeout=1200)
review=ROOT/'references/review/round6/surface-mapping-v2';review.mkdir(exist_ok=False)
(review/'transport.stderr.log').write_bytes(r.stderr)
if r.returncode:raise SystemExit(r.stderr.decode(errors='replace'))
subprocess.run(['scp','-q','yan_yun_agent:'+remote+'/fixture-output.tar.gz',str(review/'fixture-output.tar.gz')],check=True)
with tarfile.open(review/'fixture-output.tar.gz') as tar:
    for m in tar.getmembers():
        if Path(m.name).is_absolute() or '..' in Path(m.name).parts or not(m.isfile() or m.isdir()):raise ValueError('unsafe_fixture_output')
    tar.extractall(review,filter='data')
receipt=load(review/'fixture-run.json')
for f in receipt['files']:
    if sha256(review/f['path'])!=f['sha256']:raise ValueError('native_fixture_hash')
print(r.stdout.decode())
