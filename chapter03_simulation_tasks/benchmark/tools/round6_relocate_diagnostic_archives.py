"""Losslessly relocate prior-round completed diagnostic compressed archives to local storage.

Local native bytes and a separately hashed compressed original are retained.
Never operates on historical20261022 runs or active/completed CFD case trees.
"""
from pathlib import Path
from datetime import datetime,timezone
import argparse,json,shlex,subprocess,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
p=argparse.ArgumentParser();p.add_argument('--group',required=True,choices=['20261025-basic-r5-v3']);a=p.parse_args()
folder=ROOT/'references/runs'/a.group;receipts=sorted((ROOT/'references/review/round5').glob('offload-'+a.group+'-*.json'))
for original_receipt in receipts:
    receipt=load(original_receipt);digest=receipt['archive_sha256'];name='retained-cases-'+digest[:20]+'.tar.gz'
    if Path(receipt['remote_lossless_archive']).parent.name != 'continuation-'+a.group:
        continue
    completed_receipt=ROOT/'references/review/round6'/('archive-relocated-'+a.group+'-'+digest[:20]+'.json')
    if completed_receipt.exists():
        saved=load(completed_receipt)
        if sha256(ROOT/saved['local_lossless_archive']['path'])!=digest:
            raise ValueError('relocated_local_archive_changed')
        continue
    remote=Path('/home/agent/principia/benchmark-build')/('continuation-'+a.group)/name
    dest=folder/'native-archives'/name;dest.parent.mkdir(exist_ok=True)
    if not dest.exists():subprocess.run(['scp','-q','yan_yun_agent:'+remote.as_posix(),str(dest)],check=True)
    if sha256(dest)!=digest:raise ValueError('local_archive_hash_mismatch')
    count=0
    with tarfile.open(dest) as tar:
        for case in receipt['cases']:
            run=load(folder/(case+'-run.json'))
            if not run.get('completed_utc'):raise ValueError('not_ended')
            for f in run['output_files']:
                path=folder/case/f['path']
                if sha256(path)!=f['sha256']:raise ValueError('local_uncompressed_native_changed')
                member=tar.getmember(case+'/'+f['path'])
                if not member.isfile():raise ValueError('nonregular_native_archive_member')
                import hashlib
                h=hashlib.sha256()
                with tar.extractfile(member) as stream:
                    for b in iter(lambda:stream.read(1048576),b''):h.update(b)
                if h.hexdigest()!=f['sha256']:raise ValueError('local_archive_native_changed')
                count+=1
    migration={'utc':datetime.now(timezone.utc).isoformat(),'group':a.group,'former_remote_archive':remote.as_posix(),
        'local_lossless_archive':{'path':dest.relative_to(ROOT).as_posix(),'sha256':digest},
        'verified_native_files':count,'uncompressed_local_originals_also_verified':True,
        'original_native_byte_changes':0,'original_20261022_files_touched':False,
        'reason':'Remote system disk reserve; prior-round completed diagnostic archive relocated to local durable storage. No raw result discarded.'}
    code='''from pathlib import Path
import hashlib,json,os,re
r=Path(%r);source=Path(%r);expected=%r;receipt=%r
if source.parent!=r or not re.fullmatch(r'retained-cases-[0-9a-f]{20}\\.tar\\.gz',source.name):raise RuntimeError('unsafe_archive')
for proc in Path('/proc').glob('[0-9]*'):
 try:
  name=(proc/'comm').read_text().strip()
  if name in {'blastFoam','blockMesh','setFields','checkMesh'} and (proc/'cwd').resolve().is_relative_to(r):raise RuntimeError('active_group_refused')
 except FileNotFoundError:pass
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
if digest(source)!=expected:raise RuntimeError('remote_archive_changed')
inode=(source.stat().st_dev,source.stat().st_ino);export=r/'export-completed.tar.gz'
same=export.exists() and (export.stat().st_dev,export.stat().st_ino)==inode
# Only redundant file links to the verified transported immutable archive are
# removed. No recursion, CFD directory or native output is a deletion target.
(r/('archive-relocated-'+expected[:20]+'.json')).write_text(json.dumps(receipt,indent=2)+'\\n')
source.unlink()
if same:export.unlink()
print(json.dumps({'relocated':True,'remote_export_was_same_archive':same,'native_files_changed':0}))
'''%(remote.parent.as_posix(),remote.as_posix(),digest,migration)
    r=subprocess.run(['ssh','-o','BatchMode=yes','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',code])],capture_output=True,text=True,check=True)
    migration['remote_relocation_receipt']=json.loads(r.stdout)
    dump(ROOT/'references/review/round6'/('archive-relocated-'+a.group+'-'+digest[:20]+'.json'),migration)
    print(json.dumps({'group':a.group,'native_files_verified_twice':count,'local_archive_sha256':digest}),flush=True)
