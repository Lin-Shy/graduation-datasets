"""Short, separately identified transport diagnostics; never original-task Gold."""
from pathlib import Path
import copy,hashlib,json,re,shlex,shutil,subprocess,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
GROUP='20261027-face-complete-r6';out=ROOT/'references/construction'/GROUP;out.mkdir(exist_ok=False)
old=ROOT/'references/construction/20261027-thermo-r6';lib=load(ROOT/'references/review/round6/native-face-trace-build-v3/build-receipt.json');names=[]
for mode in ('faceCompleteTrace',):
    name='B02-1-early-'+mode;names.append(name);case=out/name;shutil.copytree(old/'B02-1-early-observe',case);b=copy.deepcopy(load(old/'B02-1-early-observe-build.json'))
    b['diagnostic'].update(library=lib['remote_root']+'/libRound6ThermoTrace.so',library_sha256=lib['library_sha256'],purpose='Trace the native phase activation flux. Upwind is a causal transport intervention, not an adopted model or an original-task success.')
    if mode=='upwindDiagnostic':
        p=case/'system/fvSchemes';s,n=re.subn(r'div\(alphaRhoPhi.c4,lambda.c4\)\s+Riemann;',r'div(alphaRhoPhi.c4,lambda.c4) Gauss upwind;',p.read_text())
        if n!=1:raise ValueError('unexpected_original_transport_scheme')
        p.write_text(s);b['diagnostic']['transport_intervention']='Only C4 activation convection: Riemann -> Gauss upwind; source, EOS, TLow, mesh, clock and pressure sensors unchanged.'
    b['input_files']=[{'path':p.relative_to(case).as_posix(),'sha256':sha256(p)} for p in sorted(case.rglob('*')) if p.is_file()]
    b['input_identity_sha256']=hashlib.sha256(json.dumps(b['input_files'],sort_keys=True).encode()).hexdigest()
    dump(out/(name+'-build.json'),b)
for n in ('run_reference.py','dispatch_reference.py'):shutil.copyfile(old/n,out/n)
archive=out.with_name(GROUP+'-input.tar.gz')
with tarfile.open(archive,'w:gz') as tar:
    for p in out.iterdir():tar.add(p,arcname=p.name)
remote='/home/agent/principia/benchmark-build/continuation-'+GROUP
subprocess.run(['scp','-q',str(archive),'yan_yun_agent:/home/agent/principia/benchmark-build/'],check=True)
code="""from pathlib import Path
import tarfile
p=Path(%r);p.mkdir(exist_ok=False)
with tarfile.open(%r) as tar:
 for m in tar.getmembers():
  if Path(m.name).is_absolute() or '..' in Path(m.name).parts or not(m.isfile() or m.isdir()):raise ValueError('unsafe_input')
 tar.extractall(p,filter='data')
"""%(remote,'/home/agent/principia/benchmark-build/'+archive.name)
subprocess.run(['ssh','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',code])],check=True)
cmd='source /data/OpenFOAM/OpenFOAM-9/etc/bashrc; source /data/OpenFOAM/blastfoam/etc/bashrc; '+shlex.join(['/data/miniconda3/bin/python3',remote+'/dispatch_reference.py','--root',remote,'--queue','early-transport','--seconds','240',*names])
r=subprocess.run(['ssh','yan_yun_agent',cmd],capture_output=True,text=True,check=True)
dump(ROOT/'references/review/round6/face-complete-dispatch.json',{'group':GROUP,'archive_sha256':sha256(archive),'dispatch':json.loads(r.stdout),'official_new_gold':False});print(r.stdout)
