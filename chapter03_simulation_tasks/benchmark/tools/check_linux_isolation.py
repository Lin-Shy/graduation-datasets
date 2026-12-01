"""Real remote negative controls and OpenFOAM integration; operator tool only."""
from pathlib import Path
import json
import shutil
import sys
import subprocess
import time
from linux_sandbox import launch

base=Path(sys.argv[1]).resolve();public=base/'isolation-public';private=base/'isolation-private'
records={}
for label,entry in [('attacks',['/usr/bin/python3','/input/probe.py',str(private/'sentinel')]),
                    ('openfoam',['/bin/bash','-c',
                      'cp -r /input/case /work/case; cd /work/case; source /data/OpenFOAM/OpenFOAM-9/etc/bashrc; source /data/OpenFOAM/blastfoam/etc/bashrc; blockMesh > log.blockMesh 2>&1; checkMesh > log.checkMesh 2>&1; grep -q "Mesh OK." log.checkMesh; test ! -e /data/OpenFOAM/blastfoam/tutorials/blastFoam; test ! -e /data/OpenFOAM/blastfoam/validation/blastWall; test ! -e /data/OpenFOAM/blastfoam/.git/config'])]:
    records[label]=launch(public,base/('isolation-work-v4-'+label),[private],entry,
                         ['/data/OpenFOAM/OpenFOAM-9','/data/OpenFOAM/blastfoam',
                          '/data/OpenFOAM/ThirdParty-9/platforms/linux64GccDPInt32/lib/openmpi-system'],timeout=120)
controls={}
for kind in ('symlink','hardlink','fifo'):
    folder=base/('isolation-invalid-v4-'+kind);folder.mkdir()
    if kind=='symlink':(folder/'escape').symlink_to(private/'sentinel')
    elif kind=='hardlink':__import__('os').link(private/'sentinel',folder/'escape')
    else:__import__('os').mkfifo(folder/'escape')
    try:launch(folder,base/('isolation-invalid-work-'+kind),[private],['/usr/bin/python3','-V'])
    except ValueError as e:controls[kind]=str(e)
    else:raise AssertionError(kind+'_accepted')
try:launch(public,base/'isolation-overlap-work',[private],['/usr/bin/python3','-V'],[str(base)])
except ValueError as e:controls['private_runtime_overlap']=str(e)
else:raise AssertionError('private_runtime_overlap_accepted')
marker='blast-benchmark-timeout-child-v5'
try:
    launch(public,base/'isolation-timeout-work',[],['/usr/bin/python3','-c',
        "import subprocess,time; subprocess.Popen(['/usr/bin/python3','-c','import time;time.sleep(60)', '"+marker+"']);time.sleep(60)"],timeout=2)
except subprocess.TimeoutExpired:
    time.sleep(.2)
    survivors=[]
    for path in Path('/proc').glob('[0-9]*/cmdline'):
        try:
            if marker.encode() in path.read_bytes():survivors.append(str(path))
        except OSError:pass
    controls['timeout_descendants_terminated']=not survivors
    assert not survivors,survivors
else:raise AssertionError('timeout_not_enforced')
records['negative_controls']=controls
(base/'isolation-receipt-v4.json').write_text(json.dumps(records,indent=2)+'\n')
print(json.dumps({k:v.get('exit_code') for k,v in records.items() if 'exit_code' in v}))
assert all(records[k]['exit_code']==0 and records[k]['private_unchanged'] and records[k]['public_unchanged'] for k in ('attacks','openfoam'))
