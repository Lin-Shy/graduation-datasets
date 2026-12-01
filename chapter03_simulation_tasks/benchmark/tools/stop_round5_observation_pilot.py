"""Stop only this version's pilot after discovering observer field writes."""
from pathlib import Path
from datetime import datetime,timezone
import json,os,signal,time
root=Path('/home/agent/principia/benchmark-build/continuation-20261025-basic-r5')
state=json.loads((root/'queue-state.json').read_text());dispatch=json.loads((root/'dispatch.json').read_text())
os.kill(dispatch['pid'],signal.SIGTERM)
targets=[]
for entry in Path('/proc').glob('[0-9]*'):
    try:
        cwd=(entry/'cwd').resolve();name=(entry/'comm').read_text().strip()
        if cwd.parent==root and name in {'blastFoam','blockMesh','setFields','checkMesh'}:
            targets.append({'pid':int(entry.name),'case':cwd.name,'process':name})
            os.killpg(int(entry.name),signal.SIGTERM)
    except (OSError,ProcessLookupError):pass
(root/'observation-pilot-stop.json').write_text(json.dumps({'utc':datetime.now(timezone.utc).isoformat(),
    'targets':targets,'reason':'blastFoam fieldMinMax name collision writes per-cell maximum fields every function-object write; observer output exceeded intended disk budget; results retained, no success claim',
    'pending_jobs_not_started':state['pending']},indent=2)+'\n')
print(json.dumps(targets))
