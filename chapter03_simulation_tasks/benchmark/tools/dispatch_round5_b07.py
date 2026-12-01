"""Wait for an observed fifth CFD slot and disk reserve, then resume to 5 ms."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,json,os,shutil,subprocess,sys,time
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
p=argparse.ArgumentParser();p.add_argument('--worker',action='store_true');a=p.parse_args()
if not a.worker:
    with (ROOT/'B07-dispatch.json').open('x') as f:
        with (ROOT/'B07-driver.log').open('xb') as log:
            child=subprocess.Popen([sys.executable,__file__,'--worker'],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        json.dump({'pid':child.pid,'started_utc':datetime.now(timezone.utc).isoformat(),'scope':'same B07-2 original 5ms task; checkpoint-only continuation'},f,indent=2)
    print((ROOT/'B07-dispatch.json').read_text());raise SystemExit(0)
deadline=time.monotonic()+14400
while time.monotonic()<deadline:
    active=[]
    for d in Path('/proc').glob('[0-9]*'):
        try:
            name=(d/'comm').read_text().strip()
            if name in {'blastFoam','blockMesh','setFields','setRefinedFields','checkMesh'}:active.append({'pid':int(d.name),'name':name})
        except OSError:pass
    free=shutil.disk_usage(ROOT).free
    state={'utc':datetime.now(timezone.utc).isoformat(),'active_cfd':active,'free_disk_bytes':free,'waiting':True}
    (ROOT/'B07-wait-state.json').write_text(json.dumps(state,indent=2)+'\n')
    if len(active)<5 and free>=2300*1024**2:break
    time.sleep(5)
else:raise SystemExit('no_resource_slot_within_wait_budget_no_restart_started')
argv=[sys.executable,str(ROOT/'resume_author_reference.py'),'--source',str(BASE/'continuation-20261022-b07-round3-2'),
    '--destination',str(BASE/'continuation-20261025-b07-r5-2'),'--case','B07-2','--seconds','14400']
state.update(waiting=False,argv=argv);(ROOT/'B07-wait-state.json').write_text(json.dumps(state,indent=2)+'\n')
raise SystemExit(subprocess.run(argv,stdin=subprocess.DEVNULL).returncode)
