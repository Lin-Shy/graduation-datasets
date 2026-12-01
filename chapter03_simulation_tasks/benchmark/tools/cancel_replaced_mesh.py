"""Cancel a specifically superseded reference subprocess; retain all evidence."""
from datetime import datetime,timezone
from pathlib import Path
import json
import os
import signal
import argparse

p=argparse.ArgumentParser();p.add_argument('--case',choices=['B01-1-fine','A01-fine'],default='B01-1-fine');args=p.parse_args()
base=Path('/home/agent/principia/benchmark-build')
old_group='v2' if args.case.startswith('B01') else 'checks'
new_group='freefield' if args.case.startswith('B01') else 'conservative'
case=base/('continuation-20261022-'+old_group)/args.case
replacement=base/('continuation-20261022-'+new_group)/args.case
original=json.loads((case.parent/(case.name+'-build.json')).read_text())
new=json.loads((replacement.parent/(replacement.name+'-build.json')).read_text())
if original['end_time_s']!=new['end_time_s'] or original['geometry']['axis_boundaries_m']!=new['geometry']['axis_boundaries_m']:
    raise SystemExit('replacement_changes_frozen_time_or_grid')
for key in ('centre_m','sphere_radius_m'):
    if original['source'][key]!=new['source'][key]:raise SystemExit('replacement_changes_nominal_source')
targets=[]
for entry in Path('/proc').glob('[0-9]*'):
    try:
        if (entry/'cwd').resolve()==case and (entry/'comm').read_text().strip() in {'blockMesh','blastFoam'}:targets.append(int(entry.name))
    except OSError:pass
if len(targets)!=1:raise SystemExit('expected_exactly_one_matching_obsolete_reference_process:'+str(targets))
record={'date_utc':datetime.now(timezone.utc).isoformat(),'case':str(case),'pids':targets,
    'reason':'Superseded centre-selected source cannot establish fixed-mass grid convergence. Replace with conservative source retaining exact axes, domain, cell count and original target end time. Original files/logs preserved; cancelled run is NOT complete Gold.',
    'target_time_s':original['end_time_s'],
    'replacement':str(replacement),'signal':'SIGTERM','solver_was_not_started':not (case.parent/(case.name+'-logs/log.blastFoam')).exists()}
log=case.parent/(case.name+'-logs/log.blastFoam')
if log.exists():
    values=__import__('re').findall(r'^Time = (\S+)',log.read_text(errors='replace'),__import__('re').M)
    record['cancelled_at_time_s']=float(values[-1]) if values else None
(case.parent/(case.name+'-cancelled.json')).write_text(json.dumps(record,indent=2)+'\n')
os.kill(targets[0],signal.SIGTERM);print(json.dumps(record))
