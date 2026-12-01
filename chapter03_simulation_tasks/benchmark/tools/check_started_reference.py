"""Independently verify a started author mesh/charge without claiming completion."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import sys
base=Path('/home/agent/principia/benchmark-build');sys.path.insert(0,str(base/'component-controls-v5'))
from evaluator.foam_mesh import read_mesh,centre_signature
from evaluator.physical_validator import validate_initial_phase_mass
p=argparse.ArgumentParser();p.add_argument('--case',type=Path,required=True);a=p.parse_args()
case=a.case;root=case.parent;build=json.loads((root/(case.name+'-build.json')).read_text());g=build['geometry']
layout={'byte_order':'little','scalar_bits':64,'label_bits':32}
mesh=read_mesh(case/'constant/polyMesh',layout);axes=g['axis_boundaries_m'];source=build['source']
expected=[[(axes[q][c[q]]+axes[q][c[q]+1])/2 for q in range(3)] for c in g['mesh_report']['fluid_blocks']]
errors=[]
if centre_signature(mesh['cell_centres_m'])!=centre_signature(expected):errors.append('actual_geometry_mismatch')
rules=[{'phase':'c4','density_kg_m3':1601,'mass_kg':4*math.pi*source['sphere_radius_m']**3/3*1601,
    'roundoff_operations_per_cell':128,'source_sphere':{'centre_m':source['centre_m'],
        'radius_m':source['sphere_radius_m'],'axis_boundaries_m':axes}}]
errors+=validate_initial_phase_mass(case,rules,layout)
log=root/(case.name+'-logs/log.checkMesh')
if not log.exists() or 'Mesh OK.' not in log.read_text():errors.append('native_checkMesh_not_passed')
record={'case':str(case),'passed_initial_geometry_and_charge':not errors,'errors':errors,
    'cell_count':mesh['cell_count'],'fluid_volume_m3':mesh['volume_m3'],
    'build_sha256':hashlib.sha256((root/(case.name+'-build.json')).read_bytes()).hexdigest(),
    'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'warning':'Initial mesh/charge evidence only; solver completion, pressure convergence and scientific approval still required.'}
(root/(case.name+'-initial-geometry.json')).write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record))
raise SystemExit(0 if not errors else 1)
