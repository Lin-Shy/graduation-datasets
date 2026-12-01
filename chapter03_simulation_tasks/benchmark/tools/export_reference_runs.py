"""Export finished runs only; running outputs are represented by progress logs."""
import argparse
import json
from pathlib import Path
import re
import tarfile
import os
from datetime import datetime,timezone


def safe_add(archive, path, arcname, boundary):
    """Materialise only internal generated links; never export a link itself."""
    if path.is_symlink():
        target=path.resolve(strict=True)
        if not target.is_relative_to(boundary.resolve()) or not target.is_file():
            raise ValueError('outward_or_directory_link:'+str(path))
        info=archive.gettarinfo(str(target),arcname)
        info.type=tarfile.REGTYPE;info.linkname='';info.size=target.stat().st_size
        with target.open('rb') as stream:archive.addfile(info,stream)
    elif path.is_dir():
        archive.addfile(archive.gettarinfo(str(path),arcname))
        for child in sorted(path.iterdir()):safe_add(archive,child,arcname+'/'+child.name,boundary)
    elif path.is_file():
        info=archive.gettarinfo(str(path),arcname)
        # Hardlinks are materialised as bytes too; extraction never creates links.
        info.type=tarfile.REGTYPE;info.linkname='';info.size=path.stat().st_size
        with path.open('rb') as stream:archive.addfile(info,stream)
    else:raise ValueError('special_export_file:'+str(path))

p=argparse.ArgumentParser();p.add_argument('--root',required=True,type=Path)
p.add_argument('--exclude-case',action='append',default=[]);a=p.parse_args()
records=[];completed=[]
for path in sorted(a.root.glob('*-run.json')):
    r=json.loads(path.read_text());name=path.name.removesuffix('-run.json')
    brief={k:v for k,v in r.items() if k!='output_files'}
    log=a.root/(name+'-logs/log.blastFoam')
    if log.exists() and not r.get('completed_utc'):
        times=re.findall(r'^Time = (\S+)',log.read_text(errors='replace'),re.M)
        brief['last_observed_time_s']=float(times[-1]) if times else None
    records.append(brief)
    if r.get('completed_utc'):completed.append(name)
(a.root/'export-progress.json').write_text(json.dumps(records,indent=2)+'\n')
(a.root/'export-capture.json').write_text(json.dumps({'captured_utc':datetime.now(timezone.utc).isoformat(),
    'kind':'operator_observed_run_progress_not_completion','completed_cases':completed},indent=2)+'\n')
temporary=a.root/('export-completed.'+str(os.getpid())+'.tar.gz')
exported=[name for name in completed if name not in a.exclude_case]
with tarfile.open(temporary,'w:gz',compresslevel=1) as t:
    for name in exported:
        for suffix in ('','-build.json','-run.json','-logs','-environment.json','-restart-origin.json'):
            if (a.root/(name+suffix)).exists():
                safe_add(t,a.root/(name+suffix),name+suffix,a.root/name if suffix=='' else a.root)
    for name in ('environment.json','export-progress.json','export-capture.json','recovery-dispatch.json','recovery-finished.json','parent-budget-queue-guard.json','reallocated-tail.json'):
        if (a.root/name).exists():t.add(a.root/name,arcname=name)
    for path in a.root.glob('*-cancelled*.json'):
        safe_add(t,path,path.name,a.root)
temporary.replace(a.root/'export-completed.tar.gz')
print(json.dumps({'completed':completed,'exported':exported,'progress_records':len(records)}))
