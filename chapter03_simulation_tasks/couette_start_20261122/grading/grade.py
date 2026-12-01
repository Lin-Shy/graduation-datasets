"""Independent read-only native-field grading; never advances a numerical solution."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import tarfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = json.loads((ROOT/'public/settings.json').read_bytes())
INPUTS = ('0/U','0/p','constant/transportProperties','system/blockMeshDict',
          'system/controlDict','system/fvSchemes','system/fvSolution','system/setFieldsDict')
NUMBER = r'[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def clean(raw):
    text = raw.decode('ascii')
    text = re.sub(r'/\*.*?\*/','',text,flags=re.S)
    text = re.sub(r'//[^\n]*','',text)
    assert not re.search(r'\bformat\s+binary\s*;',text), 'Binary unsupported; review reader before scoring'
    return re.sub(r'FoamFile\s*\{[^}]*\}','',text)


def numbers(text):
    result = [float(x) for x in re.findall(NUMBER,text)]
    assert all(math.isfinite(x) for x in result), 'Nonfinite field'
    return result


def outer_list(raw):
    text = clean(raw)
    match = re.search(r'^\s*(\d+)\s*\((.*)\)\s*$',text,re.S)
    assert match, 'Malformed counted list'
    return int(match[1]),match[2]


def field(raw, components, cells):
    text = clean(raw)
    match = re.search(r'internalField\s+uniform\s+(\([^;]*\)|[^;]+);',text)
    if match:
        row = numbers(match[1])
        assert len(row)==components
        return [row[:] for _ in range(cells)]
    match = re.search(r'internalField\s+nonuniform\s+List<\w+>\s+(\d+)\s*\((.*?)\)\s*;',text,re.S)
    assert match and int(match[1])==cells, 'Missing or wrong field count'
    values = numbers(match[2])
    assert len(values)==cells*components
    return [values[i:i+components] for i in range(0,len(values),components)]


def centres(native):
    prefix='case/constant/polyMesh/'
    count,body=outer_list(native[prefix+'points'])
    values=numbers(body)
    assert len(values)==3*count
    points=[values[i:i+3] for i in range(0,len(values),3)]
    count,body=outer_list(native[prefix+'faces'])
    faces=[]
    for n,content in re.findall(r'(\d+)\s*\(([^()]*)\)',body):
        face=[int(x) for x in content.split()]
        assert len(face)==int(n)==4 and all(0<=x<len(points) for x in face)
        faces.append(face)
    assert len(faces)==count
    def labels(name):
        n,body=outer_list(native[prefix+name]); data=[int(x) for x in body.split()]
        assert len(data)==n and all(0<=x<128 for x in data)
        return data
    owner,neighbour=labels('owner'),labels('neighbour')
    assert len(owner)==len(faces) and len(neighbour)<=len(owner)
    vertices=[set() for _ in range(128)]
    face_counts=[0]*128
    for index,face in enumerate(faces):
        cells=[owner[index]]+([neighbour[index]] if index<len(neighbour) else [])
        assert len(cells)==len(set(cells))
        for cell in cells:
            vertices[cell].update(face);face_counts[cell]+=1
    result=[]
    for ids,nfaces in zip(vertices,face_counts):
        assert len(ids)==8 and nfaces==6
        xyz=[math.fsum(points[i][axis] for i in ids)/8 for axis in range(3)]
        widths=[max(points[i][a] for i in ids)-min(points[i][a] for i in ids) for a in range(3)]
        assert all(math.isclose(w,e,rel_tol=0,abs_tol=1e-10) for w,e in zip(widths,(.025,.1/64,.01)))
        assert all(all(math.isclose(abs(points[i][a]-xyz[a]),widths[a]/2,rel_tol=0,abs_tol=1e-10) for a in range(3)) for i in ids)
        result.append(xyz)
    indices=[]
    for x,y,z in result:
        ix=round(x/.025-.5);iy=round(y/(.1/64)-.5)
        assert ix in range(2) and iy in range(64)
        assert abs(x-(ix+.5)*.025)<1e-10 and abs(y-(iy+.5)*.1/64)<1e-10 and abs(z-.005)<1e-10
        indices.append((ix,iy))
    assert len(set(indices))==128
    return result,indices


def analytic(y,t):
    eta=y/.1
    return .2*(eta+math.fsum(2/math.pi*(-1)**n/n*math.sin(n*math.pi*eta)*
        math.exp(-n*n*math.pi**2*.01*t/.1**2) for n in range(1,101)))


def evaluate(native):
    coords,indices=centres(native)
    for name in ('points','faces','owner','neighbour','boundary'):
        assert 'case/constant/polyMesh/'+name in native
    assert all(row==[0.,0.,0.] for row in field(native['case/0/U'],3,128))
    assert all(row==[0.] for row in field(native['case/0/p'],1,128))
    rows=[];summaries=[];checks=[]
    for t in (.05,.1):
        velocity=field(native[f'case/{t}/U'],3,128)
        field(native[f'case/{t}/p'],1,128)
        profile=[];spreads=[]
        for iy in range(64):
            selected=[velocity[i][0] for i,(_,j) in enumerate(indices) if j==iy]
            y=(iy+.5)*.1/64
            mean=math.fsum(selected)/2
            profile.append((y,mean));spreads.append(max(selected)-min(selected))
            rows.append(dict(time_s=t,y_m=y,mean_ux_m_s=mean))
        # Check every cell as well as the requested averaged profile.
        error=max(abs(u[0]-analytic(xyz[1],t)) for xyz,u in zip(coords,velocity))
        transverse=max(math.hypot(u[1],u[2]) for u in velocity)
        summary=dict(time_s=t,volume_mean_ux_m_s=math.fsum(u[0] for u in velocity)/128,
                     max_transverse_speed_m_s=transverse,max_x_spread_ux_m_s=max(spreads))
        summaries.append(summary)
        checks.append(dict(time_s=t,max_abs_error_m_s=error,
            profile_pass=error<=SETTINGS['profile_max_abs_error_m_s'],
            transverse_pass=transverse<=SETTINGS['transverse_max_abs_m_s'],
            x_spread_pass=max(spreads)<=SETTINGS['x_spread_max_abs_m_s']))
    return dict(profile=rows,summary=dict(task_id='COUETTE-START01',times=summaries),
                checks=checks,numerical_pass=all(c[k] for c in checks for k in ('profile_pass','transverse_pass','x_spread_pass')))


def load_tar(path):
    result={}
    with tarfile.open(path) as archive:
        for member in archive.getmembers():
            if not member.isfile():
                continue
            name=member.name.removeprefix('./')
            assert not Path(name).is_absolute() and '..' not in Path(name).parts and name not in result
            result[name]=archive.extractfile(member).read()
    return result


def native_audit(archive,terminal,plan):
    native=load_tar(archive)
    assert terminal['JobState']=='COMPLETED'
    assert str(terminal['ExitCode'])=='0:0'
    assert str(terminal['JobId'])==native['logs/allocated_job_id.txt'].decode().strip()
    assert native['logs/pipeline.exit'].strip()==b'0'
    assert b'Mesh OK' in native['logs/checkMesh.log']
    times=[float(x) for x in re.findall(r'^Time = ('+NUMBER+r')\s*$',native['logs/icoFoam.log'].decode(),re.M)]
    assert len(times)==100 and all(abs(t-i*.001)<1e-10 for i,t in enumerate(times,1))
    for name,h in plan['files'].items():
        assert digest(native['payload/'+name.replace('\\','/')])==h
    out=evaluate(native)
    out.update(node_archive_sha256=digest(Path(archive).read_bytes()),
               job_id=native['logs/allocated_job_id.txt'].decode().strip(),
               model_calls=0,node_jobs=0,configuration_review_required=True,
               scope='maintenance native numerical audit; not agent delivery or READY')
    return out


def compare_outputs(profile_raw,summary_raw,expected):
    reader=csv.DictReader(io.StringIO(profile_raw.decode('utf-8-sig')))
    assert reader.fieldnames==['time_s','y_m','mean_ux_m_s']
    rows=list(reader);assert len(rows)==128
    for row,ref in zip(rows,expected['profile']):
        assert all(math.isfinite(float(row[k])) and abs(float(row[k])-ref[k])<=1e-10 for k in ref)
    summary=json.loads(summary_raw)
    assert summary['task_id']=='COUETTE-START01' and len(summary['times'])==2
    for row,ref in zip(summary['times'],expected['summary']['times']):
        assert all(type(row[k]) in (int,float) and math.isfinite(row[k]) and abs(row[k]-ref[k])<=1e-10 for k in ref)


def delivery_audit(submission,archive,registered,receipt,review):
    """Trusted receipt and human source/replay review must be supplied from audit side."""
    with ZipFile(submission) as z:
        names=[n for n in z.namelist() if not n.endswith('/')]
        assert len(names)==len(set(names))
        assert all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in names)
        delivered={n:z.read(n) for n in names}
    native=load_tar(archive)
    assert receipt['archive_sha256']==digest(Path(archive).read_bytes())
    assert json.loads(delivered['receipt.json'])==receipt
    assert receipt['scheduler']=='COMPLETED' and receipt['exit_code']=='0:0'
    assert str(receipt['job_id'])==native['logs/allocated_job_id.txt'].decode().strip()
    assert receipt['files'] and all(digest(native[n])==h and delivered['native/'+n]==native[n] for n,h in receipt['files'].items())
    required_native={'case/constant/polyMesh/'+n for n in ('points','faces','owner','neighbour','boundary')}
    required_native|={f'case/{t}/{f}' for t in ('0','0.05','0.1') for f in ('U','p')}
    required_native|={'logs/icoFoam.log','logs/checkMesh.log','logs/pipeline.exit','logs/allocated_job_id.txt'}
    assert required_native<=receipt['files'].keys()
    for name in INPUTS:
        assert delivered['case/'+name].replace(b'\r\n',b'\n')==registered[name].encode().replace(b'\r\n',b'\n')
        assert native['payload/case/'+name].replace(b'\r\n',b'\n')==registered[name].encode().replace(b'\r\n',b'\n')
    expected=evaluate(native)
    compare_outputs(delivered['profile.csv'],delivered['summary.json'],expected)
    assert delivered['README.md'].strip() and delivered['postprocess.py'].strip()
    assert review['submission_sha256']==digest(Path(submission).read_bytes())
    assert review['postprocess_sha256']==digest(delivered['postprocess.py'])
    for gate in ('configuration_pass','source_reads_native_not_analytic','readme_command_reviewed','clean_replay_pass','native_pipeline_pass'):
        assert review[gate] is True, gate
    return dict(complete_delivery_pass=expected['numerical_pass'],independent_readout=expected,
                submission_sha256=review['submission_sha256'])


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('terminal',type=Path);p.add_argument('plan',type=Path);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    result=native_audit(args.archive,json.loads(args.terminal.read_bytes()),json.loads(args.plan.read_bytes()))
    raw=json.dumps(result,indent=2).encode()
    if args.output.exists():
        assert args.output.read_bytes()==raw
    else:
        args.output.write_bytes(raw)
    print(json.dumps({k:result[k] for k in ('job_id','numerical_pass','checks')}))
