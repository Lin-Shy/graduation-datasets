"""Lossless unit conversion of A03 active channels, with NO baseline/time fitting.

Output is pressure_recorded_pa, deliberately not admitted as overpressure truth
until the pressure baseline and physical time-zero mapping are frozen.
"""
from __future__ import annotations
import csv
import json
import math
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,sha256,load


def convert(raw_path,output_path):
    lines=raw_path.read_text(encoding='utf-8-sig').splitlines()
    header=next(i for i,line in enumerate(lines) if line.startswith('Time\t'))
    labels=lines[header].split();units=lines[header+1].split()
    active=['Pi02','Pi03','Pi04']
    indices=[labels.index(x) for x in active]
    if units[0]!='s' or any(units[i]!='Bar' for i in indices):raise ValueError('unexpected_raw_units')
    output_path.parent.mkdir(parents=True,exist_ok=True)
    times=[];ranges={sid:[math.inf,-math.inf] for sid in active}
    with output_path.open('w',encoding='utf8',newline='') as out:
        writer=csv.writer(out);writer.writerow(['time_s','sensor_id','pressure_recorded_pa'])
        for line in lines[header+2:]:
            if not line.strip():continue
            cells=line.split();t=float(cells[0])
            if not math.isfinite(t) or times and t<=times[-1]:raise ValueError('nonmonotone_raw_time')
            times.append(t)
            for sensor,index in zip(active,indices):
                value=float(cells[index])*100000
                if not math.isfinite(value):raise ValueError('nonfinite_pressure')
                ranges[sensor][0]=min(ranges[sensor][0],value);ranges[sensor][1]=max(ranges[sensor][1],value)
                writer.writerow([format(t,'.12g'),sensor,format(value,'.12g')])
    steps=[b-a for a,b in zip(times,times[1:])]
    return {'raw_sha256':sha256(raw_path),'processed_sha256':sha256(output_path),'samples_per_sensor':len(times),
            'start_s':times[0],'end_s':times[-1],'minimum_step_s':min(steps),'maximum_step_s':max(steps),
            'active_channels':active,'pressure_ranges_recorded_pa':ranges,
            'unit_conversion':'Bar * 100000 -> Pa','baseline_subtraction':None,'time_shift_s':0,
            'comparison_admitted':False,'reason':'physical time zero and pressure baseline not yet independently frozen'}


def main():
    directory=ROOT/'references/experiments/mendeley-zv7y78twd9-v2'
    quality={}
    for path in sorted((directory/'raw').glob('C4_20g*.txt')):
        quality[path.name]=convert(path,directory/'processed'/(path.stem+'.csv'))
    dump(directory/'data_quality.json',{'status':'unit_conversion_verified_comparison_pending',
         'processing_script_sha256':sha256(Path(__file__)),'files':quality,
         'excluded_trial':'C4_20g003.txt','exclusion_basis':'original paper section 2.2 / Fig.4 omits test 3 for irregularities; raw file retained',
         'cautions':['Pi01/Pi11/Pi12/Pi13/Pi14 channels are not the three active internal comparison sensors of series1',
                     'paper section 3.2.4 limits impulse comparisons to 4 ms due to drift; no full-window impulse computed',
                     'paper synchronizes numerical signals to experiment; benchmark has NOT adopted fitted synchronization']})
    metadata={'source_id':'mendeley','doi':'10.17632/zv7y78twd9.2','version':2,'license':'CC-BY-4.0',
       'condition_id':'Di200mm/series1/20g-repeatability','primary_trial':'C4_20g001.txt',
       'uncertainty_trials':['C4_20g002.txt','C4_20g004.txt'],'excluded_trial':'C4_20g003.txt',
       'geometry':{'inner_diameter_m':0.2,'outer_diameter_m':0.25,'length_m':3.0,'boundary':'open-ended rigid steel cylinder'},
       'source_condition':{'nominal_mass_kg':0.020,'reported_cap_equivalent_kg_approx':0.002,'material':'C-4','shape':'sphere','source':'paper section 2.1, PDF pp.2-3; numerical EOS not yet calibrated'},
       'sampling_hz':500000,'sampling_evidence':'paper section 2.1; raw time spacing 2 microseconds',
       'sensor_model':'Kulite HKS-375 (M), flush wall mounted',
       'pressure_definition':'recorded_bar; overpressure baseline pending independent verification',
       'pressure_unit_raw':'Bar','time_unit_raw':'s','time_zero_definition':None,
       'candidate_impulse_window_s':[0,0.004],'impulse_window_frozen':False,
       'geometry_evidence':['raw/setup_sketch_200mm_1.pdf page 1','paper section 2.1 / Fig.2, PDF page 3'],
       'status':'raw_download_verified_mapping_pending','raw_readonly_policy':'hash verified; never modify raw in place'}
    dump(directory/'experiment_metadata.yaml',metadata)
    dump(directory/'mapping.yaml',{'status':'candidate_not_frozen','coordinate_system':'origin at source center; x toward instrumented opening; representative wall azimuth y=+0.1 m; axisymmetric equivalence requires review',
       'length_unit':'m','sampling_kind':'wall_static_pressure','sensors':[
        {'experiment_sensor_id':s,'candidate_position_m':[x,.1,0.],'axial_distance_from_source_m':x,'normal':None,'cfd_patch':None} for s,x in [('Pi02',.6),('Pi03',1.3),('Pi04',1.4)]],
       'interpolation_method':None,'pressure_baseline_pa':None,'time_offset_s':None,
       'unresolved':['azimuth/normal and patch mapping require freeze','no optimization of time shift allowed','initial trigger origin cannot be inferred from Header time format: Absolute']})
    # Conversion must never reset the task's subsequently frozen physical input
    # or append duplicate score quantities. Task reconciliation has its own tool.
    print(json.dumps({name:{'samples':row['samples_per_sensor'],'end_s':row['end_s']} for name,row in quality.items()}))


if __name__=='__main__':main()
