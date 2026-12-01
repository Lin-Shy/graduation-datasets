"""Verify the transferred fixture bytes and final native fields without extraction."""
from pathlib import Path,PurePosixPath
import hashlib
import sys
import tarfile
import argparse
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.foam_fields import read_field
base=ROOT/'references/isolation/v14';manifest=load(base/'fixture-files.json');archive=base/'fixture-completed.tar.gz'
parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=base/'verification.json');args=parser.parse_args()
if sha256(archive)!=manifest['archive_sha256']:raise ValueError('fixture_archive_hash')
class MemoryField:
    def __init__(self,data):self.data=data
    def read_bytes(self):return self.data
checks={}
with tarfile.open(archive) as tar:
    members=tar.getmembers();names=[m.name for m in members]
    if len(names)!=len(set(names)):raise ValueError('duplicate_fixture_member')
    for m in members:
        if PurePosixPath(m.name).is_absolute() or '..' in PurePosixPath(m.name).parts or not (m.isfile() or m.isdir()):raise ValueError('unsafe_fixture_archive')
    for row in manifest['case_files']:
        data=tar.extractfile('case/'+row['path']).read()
        if len(data)!=row['bytes'] or hashlib.sha256(data).hexdigest()!=row['sha256']:raise ValueError('fixture_file_hash:'+row['path'])
    receipt=tar.extractfile('lifecycle-receipt.json').read()
    if hashlib.sha256(receipt).hexdigest()!=manifest['receipt_sha256'] or sha256(ROOT/'docs/isolation-lifecycle-v14.json')!=manifest['receipt_sha256']:raise ValueError('fixture_receipt_hash')
    for name,dims in [('p',[1,-1,-2,0,0,0,0]),('rho',[1,-3,0,0,0,0,0]),('T',[0,0,0,1,0,0,0]),('alpha.c4',[0]*7),('lambda.c4',[0]*7)]:
        f=read_field(MemoryField(tar.extractfile('case/0.003/'+name).read()),{'byte_order':'little','scalar_bits':64,'label_bits':32})
        if f['dimensions']!=dims:raise ValueError('fixture_field_dimensions:'+name)
        values=f['internal']
        if name in ('p','rho','T') and min(values)<=0:raise ValueError('fixture_nonpositive_field:'+name)
        if name in ('alpha.c4','lambda.c4') and (min(values)<0 or max(values)>1):raise ValueError('fixture_phase_bounds:'+name)
        checks[name]={'minimum':min(values),'maximum':max(values),'stored_values':len(values),'dimensions':dims}
dump(args.output,{'passed':True,'verified_case_files':len(manifest['case_files']),'final_fields':checks,
    'archive_sha256':sha256(archive),'receipt_sha256':manifest['receipt_sha256'],
    'scope':'Actual transferred fixture checks; no task scientific approval or formal Agent N score.'})
print('verified',len(manifest['case_files']),'fixture files and final native fields')
