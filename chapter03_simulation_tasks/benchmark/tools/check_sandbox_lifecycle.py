"""Operator-only full solver lifecycle fixture, never an Advanced Agent input."""
from pathlib import Path
import hashlib
import json
import re
import shutil
import sys
import time
from linux_sandbox import launch

base=Path('/home/agent/principia/benchmark-build')
deadline=time.monotonic()+21600
while time.monotonic()<deadline:
    state=json.loads((base/'fixed-author-pool-state.json').read_text())
    if not state['pending'] and not state['active']:break
    if '--available-slot' in sys.argv and not state['pending']:
        running=0
        for entry in Path('/proc').glob('[0-9]*/comm'):
            try:running+=entry.read_text().strip() in ('blastFoam','blockMesh','setFields','checkMesh')
            except OSError:pass
        if running<7:break
    time.sleep(5)
else:raise SystemExit('fixture_wait_budget_exhausted')
target=base/'isolation-v14-lifecycle'
if target.exists():raise SystemExit('fixture_directory_exists')
target.mkdir();public=target/'operator-fixture-input';public.mkdir()
reference=base/'continuation-20261022-conservative'
build=json.loads((reference/'A10-build.json').read_text())
# Only pristine input bytes are extracted from the reviewed construction archive.
import tarfile
fixture_archive=base/'isolation-A10-pristine-v12.tar.gz'
with tarfile.open(fixture_archive) as archive:
    archived_build=json.load(archive.extractfile('A10-build.json'))
    if archived_build['input_identity_sha256']!=build['input_identity_sha256']:raise SystemExit('fixture_build_identity')
    for row in build['input_files']:
        member=archive.getmember('A10/'+row['path'])
        if not member.isfile():raise SystemExit('fixture_input_not_regular')
        data=archive.extractfile(member).read()
        if hashlib.sha256(data).hexdigest()!=row['sha256']:raise SystemExit('fixture_input_hash')
        out=public/'case'/row['path'];out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(data)
private=target/'fixture-private';private.mkdir();(private/'sentinel').write_text('not mounted')
command=['/bin/bash','-c','cp -r /input/case /work/case && cd /work/case || exit 1; '
    'source /data/OpenFOAM/OpenFOAM-9/etc/bashrc; source /data/OpenFOAM/blastfoam/etc/bashrc; '
    'set -e; test "$WM_PROJECT_VERSION" = 9; command -v foamDictionary blockMesh setFields checkMesh blastFoam > /work/runtime-tools.txt; '
    'ldd "$(command -v blastFoam)" > log.dependencies; if grep -q "not found" log.dependencies; then exit 1; fi; '
    "printf '%s\n' 'FoamFile {version 2.0; format ascii; class dictionary; object dynamicCheck;}' "
    "'value #calc \"2.0*3.0\";' > dynamicCheck; "
    'foamDictionary dynamicCheck -expand -entry value -value > log.dynamicCode 2>&1; grep -qx 6 log.dynamicCode; '
    'blockMesh > log.blockMesh 2>&1; setFields > log.setFields 2>&1; checkMesh > log.checkMesh 2>&1; '
    'blastFoam > log.blastFoam 2>&1']
receipt=launch(public,target/'work',[private],command,
    ['/data/OpenFOAM/OpenFOAM-9','/data/OpenFOAM/blastfoam',
     '/data/OpenFOAM/ThirdParty-9/platforms/linux64GccDPInt32/lib/openmpi-system'],timeout=1200)
case=target/'work/case';log=case/'log.blastFoam'
text=log.read_text(errors='replace') if log.exists() else ''
times=re.findall(r'^Time = (\S+)',text,re.M)
receipt['solver_observed_time_s']=float(times[-1]) if times else None
receipt['original_target_time_s']=build['end_time_s']
receipt['solver_end_marker']=bool(re.search(r'^End\s*$',text,re.M))
receipt['mesh_ok']=(case/'log.checkMesh').exists() and 'Mesh OK.' in (case/'log.checkMesh').read_text()
probe=case/'postProcessing/probes/0/p';other=reference/'A10/postProcessing/probes/0/p'
receipt['pressure_native_sha256']=hashlib.sha256(probe.read_bytes()).hexdigest() if probe.exists() else None
receipt['operator_reference_pressure_sha256']=hashlib.sha256(other.read_bytes()).hexdigest()
receipt['pressure_native_bitwise_equal']=receipt['pressure_native_sha256']==receipt['operator_reference_pressure_sha256']
receipt['dynamicCode_libraries']=[{'path':p.relative_to(case).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    for p in case.rglob('libcodeStream*.so')]
receipt['dynamicCode_executed']=bool(receipt['dynamicCode_libraries'] and (case/'log.dynamicCode').exists()
    and '#calcEntry' in (case/'log.dynamicCode').read_text())
receipt['passed']=bool(receipt['exit_code']==0 and receipt['public_unchanged'] and receipt['private_unchanged']
    and receipt['dynamicCode_executed'] and receipt['mesh_ok'] and receipt['solver_end_marker'] and receipt['solver_observed_time_s']>=build['end_time_s'])
receipt['scope']='Operator isolation integration fixture; no Agent was supplied the private A10 Gold; no model/Agent experiment and no ready promotion.'
receipt['fixture_archive_sha256']=hashlib.sha256(fixture_archive.read_bytes()).hexdigest()
receipt['dispatch_policy']='Available CPU slot after author pool had no pending jobs' if '--available-slot' in sys.argv else 'After author pool completion'
(target/'lifecycle-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps({k:receipt[k] for k in ('passed','exit_code','solver_observed_time_s','pressure_native_bitwise_equal')}))
raise SystemExit(0 if receipt['passed'] else 1)
