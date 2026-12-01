"""Audit the four preserved records; never fit baseline or time shifts."""
import csv
from pathlib import Path
import statistics
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,sha256

d=ROOT/'references/experiments/mendeley-zv7y78twd9-v2'
records=[]
for p in sorted((d/'raw').glob('C4_20g*.txt')):
    lines=p.read_text(encoding='utf-8-sig').splitlines()
    h=next(i for i,s in enumerate(lines) if s.startswith('Time\t'))
    names=lines[h].split();units=lines[h+1].split()
    values=[[float(x) for x in line.split()] for line in lines[h+2:] if line.strip()]
    if any(len(row)!=len(names) for row in values):raise ValueError('column_count')
    report={'trial':p.name,'raw_sha256':sha256(p),'samples':len(values),'channel_units':dict(zip(names,units)),
        'time_s':[values[0][0],values[-1][0]],'included_primary_analysis':p.stem!='C4_20g003',
        'physical_zero_verified':False,'pressure_baseline_verified':False,'sensors':{}}
    for sid in ('Pi02','Pi03','Pi04','Triggr'):
        j=names.index(sid);v=[r[j] for r in values]
        tail=[r[j] for r in values if r[0]>=.035]
        report['sensors'][sid]={'minimum_raw':min(v),'maximum_raw':max(v),'first_sample_raw':v[0],
            'time_of_maximum_recorded_s':values[v.index(max(v))][0],
            'last_5ms_median_raw':statistics.median(tail),'last_5ms_range_raw':[min(tail),max(tail)]}
    records.append(report)
dump(d/'trigger_and_baseline_audit.json',{'records':records,
    'paper_evidence':{'geometry':'PDFp3 Fig2; internal sensor axial distances0.6/1.3/1.4m',
        'trial3_exclusion':'PDFp3 section2.2',
        'postprocessing':'PDFp7 section3.2: ambient subtraction, crop/zero prefront and fitted alignment at first gauge',
        'drift':'PDFp10 section3.2.2 and p13 section3.2.4: late drift; comparisons at4ms'},
    'comparison_policy':{'baseline_correction':'none','time_shift_s':0,
        'pressure_history_window_s':None,'positive_impulse_window_s':None,'comparison_admitted':False},
    'unblock_evidence_required':['DAQ trigger-to-detonation delay or independently calibrated physical time origin',
        'Explicit pressure calibration/baseline convention for recorded channels',
        'A fixed complete first-positive/4ms integration window expressed on that calibrated time axis'],
    'conclusion':'Raw numerical records and trigger channel exist, but Header time format: Absolute is not a physical detonation-time certificate. Paper best-fit synchronization is not adopted.'})
print('audited',len(records),'preserved raw records; experimental comparison remains not_evaluable')
