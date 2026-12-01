"""Validate native surface labels and native probe coordinates for all25 sensors."""
from pathlib import Path
import math,re,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
folder=ROOT/'references/review/round6/surface-mapping-v2';b=load(folder/'fixture-build.json');run=load(folder/'fixture-run.json')
def proof(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)}
rows=[]
for sensor in b['sensors']:
    p=folder/'A05-surface-labels/postProcessing'/sensor['sensor_id']/'0/p';text=p.read_text();m=re.search(r'# Probe 0 \(([^()]*)\)',text)
    position=list(map(float,m[1].split()));samples=[list(map(float,l.split())) for l in text.splitlines() if l.strip() and not l.startswith('#')]
    errors=[]
    # Printed decimal header vs binary64 input: allow only eight IEEE754 ULPs
    # per coordinate, fixed independently of observed pressure or geometry error.
    coordinate_roundoff=[8*math.ulp(max(1.,abs(x))) for x in sensor['position_m']]
    if any(abs(a-b)>u for a,b,u in zip(position,sensor['position_m'],coordinate_roundoff)):errors.append('native_probe_location_changed')
    if samples!=[[0.,sensor['prescribed_label_pressure_Pa']]]:errors.append('wrong_native_surface_label')
    rows.append({'sensor_id':sensor['sensor_id'],'patch':sensor['patch'],'native_position_m':position,
        'original_position_m':sensor['position_m'],'normal_from_solid_to_fluid':sensor['normal_from_solid_to_fluid'],
        'native_pressure_Pa':samples[0][1],'prescribed_label_pressure_Pa':sensor['prescribed_label_pressure_Pa'],
        'coordinate_roundoff_budget_m':coordinate_roundoff,'native_coordinates_bitwise_equal':position==sensor['position_m'],
        'mapping_check_passed':not errors,'errors':errors,'file':proof(p)})
surface=[]
for task,name,parts in [('A02','log.A02-surfaceCheck',1),('A05','log.A05-surfaceCheck',4)]:
    p=folder/name;s=p.read_text();surface.append({'task_id':task,'native_surface_closed':'Surface is closed. All edges connected to two faces.' in s,
        'native_connected_components':int(re.search(r'Number of unconnected parts\s*:\s*(\d+)',s)[1]),'expected_components':parts,'file':proof(p)})
passed=all(r['mapping_check_passed'] for r in rows) and all(c['exit_code']==0 for c in run['commands'])
dump(ROOT/'references/review/round6/surface-mapping-result.json',{'passed':passed,'A05_native_sensor_count':len(rows),'sensors':rows,'native_surfaces':surface,
    'native_checkMesh_OK':'Mesh OK.' in (folder/'log.checkMesh').read_text(),'files':[proof(folder/'fixture-build.json'),proof(folder/'fixture-run.json')],
    'scope':'Actual OpenFOAM9 patchProbes on prescribed, distinct surface labels, with zero displacement. Verifies nominal geometry-to-patch identity, not the experimental normal metrology, board thickness, physical source model, trigger clock, or blast pressure.',
    'original_digitization_review_repeated':False,'formal_experiment_scoring_eligible':False,'new_gold':False})
print('A05 native patch mapping',sum(r['mapping_check_passed'] for r in rows),'/',len(rows),'passed',passed)
