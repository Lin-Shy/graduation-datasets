from __future__ import annotations
import csv
import math
import re
from .task_loader import safe_path
from .numerical_metrics import time_axis, vector
from .execution_validator import final_time


def read_probe(case,probe,contract):
    """Read actual solver probe scalar output; position comes from its header."""
    path=safe_path(case,probe['path'])
    text=path.read_text(encoding='utf8')
    index=probe['column_index']
    positions={int(n):[float(v) for v in xyz.split()] for n,xyz in re.findall(r'^# Probe (\d+) \(([^)]+)\)',text,re.M)}
    observed=positions.get(index)
    tolerance=probe.get('coordinate_tolerance_m',0.)
    if not isinstance(tolerance,(int,float)) or not math.isfinite(tolerance) or tolerance<0:raise ValueError('invalid_coordinate_tolerance')
    if observed is None or len(observed)!=3 or len(probe['position_m'])!=3 or not all(math.isfinite(x) for x in observed+probe['position_m']) or any(abs(a-b)>tolerance for a,b in zip(observed,probe['position_m'])):
        raise ValueError('probe_position_mismatch')
    t=[];p=[]
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith('#'):continue
        cells=line.split()
        if len(cells)!=len(positions)+1:raise ValueError('probe_column_count')
        t.append(float(cells[0]));p.append(float(cells[index+1]))
    time_axis(t);vector(p)
    if probe['input_pressure_unit']!='Pa':raise ValueError('probe_units_must_be_Pa')
    definition=probe['input_pressure_definition']
    if definition=='absolute_static':p=[v-probe['baseline_pa'] for v in p]
    elif definition!='gauge_static':raise ValueError('unsupported_probe_pressure_definition')
    return {'time_s':t,'overpressure_pa':p,'time_unit':'s','pressure_unit':'Pa','observed_position_m':observed,
            **{key:probe[key] for key in ('sensor_id','position_m','sampling_kind','normal')},
            **{key:contract[key] for key in ('condition_id','coordinate_system','pressure_definition')}}


def read_csv_series(root,target):
    with safe_path(root,target['path']).open(encoding='utf8',newline='') as handle:
        rows=list(csv.DictReader(handle))
    selected=[r for r in rows if r['sensor_id']==target['sensor_id']]
    result={key:target[key] for key in ('sensor_id','position_m','sampling_kind','normal','condition_id','coordinate_system','pressure_definition','time_unit','pressure_unit')}
    result['time_s']=[float(r['time_s']) for r in selected]
    result['overpressure_pa']=[float(r['overpressure_pa']) for r in selected]
    time_axis(result['time_s']);vector(result['overpressure_pa'])
    return result


def validate_output(case,contract):
    errors=[];series={}
    try:
        _,directory=final_time(case)
        for field in contract['required_fields']:
            if not safe_path(directory,field).is_file():errors.append('missing_final_field:'+field)
    except ValueError as e:errors.append(str(e))
    for probe in contract['probes']:
        try:
            s=read_probe(case,probe,contract)
            start,end=probe['window_s']
            if s['time_s'][0]>start or s['time_s'][-1]<end:raise ValueError('incomplete_probe_window')
            series[probe['sensor_id']]=s
        except (ValueError,OSError,KeyError) as e:errors.append(f"invalid_probe:{probe['sensor_id']}:{e}")
    return errors,series
