"""Read-only source/binary/dependency capture from the actual remote installation."""
from pathlib import Path
from datetime import datetime,timezone
import json
import shlex
import subprocess
import sys
import shutil
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,sha256


def main():
    out=ROOT/'references/review/round4/native-source'
    out.mkdir(parents=True,exist_ok=True)
    if (out/'capture.json').is_file():
        shutil.copyfile(out/'capture.json',out/('capture-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json'))
    script='''from pathlib import Path
import json,hashlib,re,subprocess
root=Path('/data/OpenFOAM/blastfoam');sources=[]
for p in sorted(root.rglob('*')):
 if p.suffix not in ('.C','.H') or not p.is_file():continue
 text=p.read_text(errors='replace')
 if (p.name in ('blastFoam.C','multiphaseCompressibleSystem.C','twoPhaseCompressibleSystem.C') or
     ('needSolve' in text and ('bool ' in text or 'inline' in text)) or
     ('postUpdate' in text and ('integrator' in str(p).lower() or 'integrationSystem' in str(p)))):
  sources.append({'path':str(p.relative_to(root)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'text':text,
   'relevant_lines':[{'line':i,'text':line} for i,line in enumerate(text.splitlines(),1)
    if any(s in line for s in ('needSolve','needUpdate','calcAlphas','postUpdate','mesh.update','runTime.write','system->','updateMesh'))]})
binary=root/'bin/blastFoam'
ldd=subprocess.run(['/bin/bash','-c','source /data/OpenFOAM/OpenFOAM-9/etc/bashrc; source /data/OpenFOAM/blastfoam/etc/bashrc; ldd "$1"','dependencies',str(binary)],capture_output=True,text=True)
paths={Path(x) for x in re.findall(r'(?:=> )?(/[^\\s()]+)',ldd.stdout) if Path(x).is_file()}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
print(json.dumps({'binary':{'path':str(binary),'sha256':digest(binary)},'ldd_stdout':ldd.stdout,
 'ldd_stderr':ldd.stderr,'ldd_exit_code':ldd.returncode,
 'dependencies':[{'path':str(p),'sha256':digest(p)} for p in sorted(paths)],'sources':sources}))
'''
    command=['ssh','-o','BatchMode=yes','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',script])]
    proc=subprocess.run(command,capture_output=True,timeout=180)
    (out/'capture.stderr.log').write_bytes(proc.stderr)
    proc.check_returncode()
    result=json.loads(proc.stdout)
    for row in result['sources']:
        path=out/row['path'];path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(row.pop('text'),encoding='utf8',newline='')
        if sha256(path)!=row['sha256']:raise ValueError('source_transfer_hash')
        row['local_path']=path.relative_to(ROOT).as_posix()
    result['captured_utc']=datetime.now(timezone.utc).isoformat()
    result['argv']=command
    result['new_solver_runs']=0
    dump(out/'capture.json',result)
    print('captured',len(result['sources']),'sources and',len(result['dependencies']),'dependencies',flush=True)


if __name__=='__main__':
    main()
