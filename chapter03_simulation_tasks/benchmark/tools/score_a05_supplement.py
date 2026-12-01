"""Extract native all25 wall histories and fixed24 experimental peak APEs.

The result is a paper-model diagnostic, not admission or an Agent score.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path


def analyze(package,case):
    spec=json.loads((package/'specification.json').read_text(encoding='utf8'))
    rows=[];provenance=[]
    for r in spec['reference_rows']:
        sensor=r['sensor_id'];samples={};errors=[]
        paths=sorted((case/'postProcessing'/sensor).glob('*/p'))
        for p in paths:
            provenance.append({'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
            for line in p.read_text().splitlines():
                if not line.strip() or line.startswith('#'):continue
                try:
                    values=[float(x) for x in line.split()]
                    if len(values)!=2:raise ValueError('expected_one_patch_probe')
                    t,x=values
                    if not math.isfinite(t) or not math.isfinite(x):raise ValueError('nonfinite')
                    if t in samples and samples[t]!=x:raise ValueError('inconsistent_duplicate')
                    samples[t]=x
                except ValueError as e:errors.append(str(e))
        complete=bool(samples) and min(samples)<=1e-7 and max(samples)>=.05-1e-12 and not errors
        peak=(max(x for t,x in samples.items() if 0<=t<=.05)-101300)/1000 if samples else None
        reference=r['reference_peak_kpa'] if r['source_valid'] else None
        assert reference is None or reference>0
        ape=100*abs(peak-reference)/reference if complete and reference is not None else None
        rows.append({'sensor_id':sensor,'reference_peak_kpa':reference,'simulation_peak_kpa':peak,
          'ape_percent':ape,'reference_valid':r['source_valid'],'sample_count':len(samples),
          'first_time_s':min(samples) if samples else None,'last_time_s':max(samples) if samples else None,
          'complete_pressure_window':complete,'read_errors':errors})
    assert len(rows)==25 and sum(r['reference_valid'] for r in rows)==24
    full=all(r['complete_pressure_window'] for r in rows)
    apes=[r['ape_percent'] for r in rows if r['ape_percent'] is not None]
    mape=sum(apes)/24 if full and len(apes)==24 else None
    return {'case_id':spec['case_id'],'identity':spec['tier'],'status':'complete_diagnostic' if full else 'incomplete_not_scored',
      'fixed_required_sensors':25,'fixed_reference_sensors':24,'complete_prediction_sensors':sum(r['complete_pressure_window'] for r in rows),
      'missing_prediction_sensors':[r['sensor_id'] for r in rows if not r['complete_pressure_window']],
      'peak_MAPE_percent':mape,'accuracy_band_diagnostic':None if mape is None else 'higher_accuracy' if mape<=15 else 'qualified' if mape<=30 else 'above_30_percent',
      'model_match_approved':False,'Gold_approved':False,'Agent_E2E_success':None,
      'task_complete':'requires_solver_end_and_all_deliverables_in_addition_to_pressure_windows',
      'APE_rows':rows,'source_files':provenance,'pressure_baseline_Pa':101300,'time_shift_s':0}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--package',required=True,type=Path);p.add_argument('--case',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    args=p.parse_args();d=analyze(args.package,args.case);args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    with args.output.with_suffix('.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(d['APE_rows'][0]));w.writeheader();w.writerows(d['APE_rows'])
    print(json.dumps({k:d[k] for k in ['status','complete_prediction_sensors','peak_MAPE_percent']}))
