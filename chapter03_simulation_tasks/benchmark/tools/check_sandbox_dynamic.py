"""Real compiler/dynamicCode integration probe with no Gold mounted."""
from pathlib import Path
import json
import sys
from linux_sandbox import launch

base=Path(sys.argv[1]).resolve()
command=['/bin/bash','-c','source /data/OpenFOAM/OpenFOAM-9/etc/bashrc; '
    'source /data/OpenFOAM/blastfoam/etc/bashrc; id -u; id -un; '
    "printf '%s\n' 'FoamFile {version 2.0; format ascii; class dictionary; object dynamicCheck;}' "
    "'value #calc \"2.0*3.0\";' > /work/dynamicCheck; "
    'foamDictionary /work/dynamicCheck -expand -entry value -value']
result=launch(base/'isolation-public',base/'dynamic-code-work-v1',[base/'isolation-private'],command,
    ['/data/OpenFOAM/OpenFOAM-9','/data/OpenFOAM/blastfoam',
     '/data/OpenFOAM/ThirdParty-9/platforms/linux64GccDPInt32/lib/openmpi-system'],timeout=180)
result['dynamic_libraries']=[str(p.relative_to(base/'dynamic-code-work-v1')) for p in (base/'dynamic-code-work-v1').rglob('libcodeStream*.so')]
result['passed']=result['exit_code']==0 and result['stdout'].strip().splitlines()[-1]=='6' and bool(result['dynamic_libraries'])
(base/'dynamic-code-receipt-v1.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ('exit_code','stdout','stderr','public_unchanged','private_unchanged')}))
raise SystemExit(0 if result['passed'] else 1)
