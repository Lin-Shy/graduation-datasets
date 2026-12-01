"""Observed peak-time differences, invariant to a common clock offset.

These are descriptive experimental quantities, NOT threshold arrival times or
an admission of absolute-time pressure-history/impulse comparison.
"""
from pathlib import Path
import csv
import statistics
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,load,sha256

base=ROOT/'references/experiments/mendeley-zv7y78twd9-v2';rows=[]
for path in sorted((base/'processed_si_v2').glob('C4_20g*.csv')):
    with path.open(newline='',encoding='utf8') as f:data=list(csv.DictReader(f))
    window=[r for r in data if 0<=float(r['time_s'])<=.004]
    peaks={sid:float(max(window,key=lambda row:float(row[sid+'_recorded_pa']))['time_s']) for sid in ('Pi02','Pi03','Pi04')}
    full={sid:float(max(data,key=lambda row:float(row[sid+'_recorded_pa']))['time_s']) for sid in peaks}
    row={'trial':path.stem,'included':path.stem!='C4_20g003','processed_sha256':sha256(path),
        'raw_peak_times_s':peaks,'full_record_maximum_also_in_first4ms':peaks==full,
        'Pi03_minus_Pi02_peak_time_s':peaks['Pi03']-peaks['Pi02'],
        'Pi04_minus_Pi03_peak_time_s':peaks['Pi04']-peaks['Pi03']}
    rows.append(row)
summary={}
for key in ('Pi03_minus_Pi02_peak_time_s','Pi04_minus_Pi03_peak_time_s'):
    values=[r[key] for r in rows if r['included']]
    summary[key]={'n':len(values),'mean_s':statistics.mean(values),'sample_sd_s':statistics.stdev(values),
        'minimum_s':min(values),'maximum_s':max(values)}
dump(base/'repeat_peak_delays.json',{'definition':'Difference of sampled maximum-pressure timestamps between sensors in recorded0..4ms; no time translation fitted.',
    'rows':rows,'summary_excluding_paper_rejected_trial003':summary,'sampling_interval_s':.000002,
    'time_origin_invariant':True,'absolute_arrival_time_verified':False,
    'experimental_pressure_calibration_verified':False,'formal_comparison_admitted':False,
    'limitations':['Peak-time differences are not threshold crossing arrival times.',
        'Sensor resonance, local peaks and peak identification require scientific review.',
        'No pressure-baseline, complete positive-phase impulse or absolute-time NRMSE is inferred.'],
    'lineage':{'path':'processed_si_v2/lineage.json','sha256':sha256(base/'processed_si_v2/lineage.json')},
    'script_sha256':sha256(Path(__file__))})
print(summary)
