"""Third conservative-source grid after large coarse/fine pressure differences."""
from pathlib import Path
import copy
import hashlib
import itertools
import json
import shutil
import sys
import tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from tools.conservative_source import regions

target=ROOT/'references/construction/20261022-a10-finer';target.mkdir(exist_ok=True)
case=target/'A10-finer'
if case.exists():raise SystemExit('existing_finer_input_refused')
base=ROOT/'references/construction/20261022-conservative'
shutil.copytree(base/'A10-fine',case);record=copy.deepcopy(load(base/'A10-fine-build.json'))
g=record['geometry'];old_axes=g['axis_boundaries_m'];axes=[]
for axis in old_axes:
    axes.append(sorted(set(axis+[round((a+b)/2,12) for a,b in zip(axis,axis[1:])])))
old_fluid={tuple(c) for c in g['mesh_report']['fluid_blocks']}
fluid=[c for c in itertools.product(*(range(len(a)-1) for a in axes)) if tuple(i//2 for i in c) in old_fluid]
g['axis_boundaries_m']=axes;g['mesh_spacing_m']=.0125
g['mesh_report']['cells']=len(fluid);g['mesh_report']['fluid_blocks']=fluid
g['mesh_report']['wall_faces']*=4
# Nineteen conformal multi-cell blocks partition the same two chambers/passage.
partitions=[[-.4,.2,.6,1.2],[-.3,-.1,.1,.3],[0.,.2,.4,.6]]
vertices=[];index={};blocks=[];faces={}
orders=[(0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1)]
face_orders=[(0,4,7,3),(1,2,6,5),(0,1,5,4),(3,7,6,2),(0,3,2,1),(4,5,6,7)]
for i,j,k in itertools.product(range(3),repeat=3):
    if i==1 and (j!=1 or k!=1):continue
    ids=[]
    for a,b,c in orders:
        point=(partitions[0][i+a],partitions[1][j+b],partitions[2][k+c])
        if point not in index:index[point]=len(vertices);vertices.append(point)
        ids.append(index[point])
    counts=[];grades=[]
    for q,start in enumerate((i,j,k)):
        left=partitions[q][start];right=partitions[q][start+1]
        section=[x for x in axes[q] if left-1e-12<=x<=right+1e-12]
        if abs(section[0]-left)>1e-12 or abs(section[-1]-right)>1e-12:raise ValueError('macro_partition_not_on_grid')
        counts.append(len(section)-1)
        grades.append('('+' '.join('('+format(b-a,'.17g')+' 1 1)' for a,b in zip(section,section[1:]))+')')
    blocks.append('hex ('+' '.join(map(str,ids))+') ('+' '.join(map(str,counts))+') simpleGrading ('+' '.join(grades)+')')
    for face_order in face_orders:
        face=tuple(ids[n] for n in face_order);faces.setdefault(tuple(sorted(face)),[]).append(face)
walls=[entry[0] for entry in faces.values() if len(entry)==1]
text='FoamFile {version 2.0; format ascii; class dictionary; object blockMeshDict;}\nconvertToMeters 1;\n'
text+='vertices ('+' '.join('('+' '.join(map(str,p))+')' for p in vertices)+');\n'
text+='blocks ('+'\n'.join(blocks)+');\nedges ();\nboundary (walls {type wall; faces ('
text+=' '.join('('+' '.join(map(str,f))+')' for f in walls)+');});\nmergePatchPairs ();\n'
(case/'system/blockMeshDict').write_text(text)
body,method=regions(g,record['source'])
(case/'system/setFieldsDict').write_text('FoamFile {version 2.0; format ascii; class dictionary; object setFieldsDict;}\n'
    'defaultFieldValues (volScalarFieldValue alpha.c4 0);\nregions (\n'+body+'\n);\n')
record['source']['volume_initialisation']=method;record['revision']='third-grid-conservative-source-20261022'
record['mesh_construction']='19 conformal multi-cell rectilinear blocks; same uniformly bisected physical cells'
record['revision_builder_sha256']=sha256(Path(__file__))
record['input_files']=[{'path':p.relative_to(case).as_posix(),'sha256':sha256(p)} for p in sorted(case.rglob('*')) if p.is_file()]
record['input_identity_sha256']=hashlib.sha256(json.dumps(record['input_files'],sort_keys=True).encode()).hexdigest()
record['condition_id']='A10-'+record['input_identity_sha256'][:16]
dump(target/'A10-finer-build.json',record);shutil.copyfile(ROOT/'tools/run_reference.py',target/'run_reference.py')
with tarfile.open(target.parent/'20261022-a10-finer-input.tar.gz','w:gz') as archive:
    for path in target.iterdir():archive.add(path,arcname=path.name)
print('third-grid cells',len(fluid),'macro blocks',len(blocks),'end_time_s',record['end_time_s'])
