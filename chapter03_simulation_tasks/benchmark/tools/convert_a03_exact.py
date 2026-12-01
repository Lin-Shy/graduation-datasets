"""Exact decimal SI conversion preserving all raw channels and trigger voltage.

New versioned outputs only. No baseline correction, time shift, channel fitting,
task edits or modification of original/previous processed data.
"""
from decimal import Decimal,localcontext
from pathlib import Path
import argparse
import csv
import json
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,load,sha256


def convert(raw,output):
    lines=raw.read_text(encoding='utf-8-sig').splitlines()
    header=next(i for i,line in enumerate(lines) if line.startswith('Time\t'))
    names=lines[header].split();units=lines[header+1].split()
    if len(names)!=len(units) or units[0]!='s' or names[-1]!='Triggr' or units[-1]!='V' or any(u!='Bar' for u in units[1:-1]):
        raise ValueError('raw_channel_units_mismatch')
    scales=[Decimal(1)]+[Decimal(100000)]*(len(names)-2)+[Decimal(1)]
    columns=['time_s']+[name+'_recorded_pa' for name in names[1:-1]]+['trigger_V']
    count=0;previous=None;steps=[]
    with output.open('w',encoding='utf8',newline='') as handle,localcontext() as ctx:
        ctx.prec=50;writer=csv.writer(handle);writer.writerow(columns)
        for line in lines[header+2:]:
            if not line.strip():continue
            values=[Decimal(x) for x in line.split()]
            if len(values)!=len(names) or not all(x.is_finite() for x in values):raise ValueError('invalid_raw_values')
            if previous is not None:
                if values[0]<=previous:raise ValueError('raw_time_not_strictly_increasing')
                steps.append(values[0]-previous)
            previous=values[0];count+=1
            writer.writerow([format(value*scale,'f') for value,scale in zip(values,scales)])
    return {'raw_file':raw.name,'raw_sha256':sha256(raw),'output':output.name,'output_sha256':sha256(output),
        'samples':count,'columns':columns,'source_columns':names,'source_units':units,
        'SI_scales_as_exact_decimal':[str(s) for s in scales],
        'minimum_step_s':str(min(steps)),'maximum_step_s':str(max(steps)),
        'row_mapping':'CSVdata row1 corresponds to first raw numeric row; no rows cropped or resampled'}


def main(check=False):
    base=ROOT/'references/experiments/mendeley-zv7y78twd9-v2';out=base/'processed_si_v2'
    manifest=out/'lineage.json'
    if check:
        metadata=load(manifest)
        for r in metadata['files']:
            if sha256(base/'raw'/r['raw_file'])!=r['raw_sha256'] or sha256(out/r['output'])!=r['output_sha256']:
                raise ValueError('conversion_lineage_hash_mismatch')
        print('four-trial exact SI conversion lineage verified');return
    if out.exists():raise ValueError('versioned_conversion_already_exists_use_check')
    out.mkdir();records=[convert(p,out/(p.stem+'.csv')) for p in sorted((base/'raw').glob('C4_20g*.txt'))]
    if len(records)!=4:raise ValueError('expected_four_preserved_trials')
    dump(manifest,{'version':'exact-SI-v2','files':records,'script_sha256':sha256(Path(__file__)),
        'python':sys.version,'decimal_precision':50,'baseline_subtracted':False,'time_shift_s':0,
        'pressure_definition':'recorded channel pressure inPa; absolute/gauge calibration unresolved',
        'experimental_comparison_admitted':False,'trial003_retained_but_excluded_primary':True,
        'primary_internal_channels':['Pi02','Pi03','Pi04'],'other_channels_and_trigger_preserved':True,
        'zero_and_window':'DAQphysical trigger origin and valid integration window still unverified'})
    print('preserved and converted',len(records),'original trials without fitting')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args();main(a.check)
