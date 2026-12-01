"""Archive source-defined R2 quantities, never fabricate a pressure history."""
from pathlib import Path
import csv,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
out=ROOT/'references/experiments/round5-johansson-msb450-shot10';out.mkdir(exist_ok=True)
pdf=ROOT/'sources/round5/johansson-msb450-2012.pdf'
source={'path':pdf.relative_to(ROOT).as_posix(),'sha256':sha256(pdf),'pdf_page_1based':119,'printed_page':'B.2','table':'B.2','shot':10,'source_location':4,'experimental_charge_mass_kg':.4}
# Last four source columns are experiments; first four below are published
# AUTODYN values and are deliberately kept in a different file.
raw='''FF01 755 .61 177 176 431 .56 168 210
FF02 142 2.38 152 160 119 2.43 141 167
FF03 50 7.64 73 71 47 8.02 54 118
FF12 25 13.35 42 42 38 13.73 40 41
FF13 13 9.28 34 35 14 9.63 35 28
BA1L 13 7.99 35 35 12 8.39 32 31
BA2L 234 2.83 155 154 110 2.90 126 147
BA3L 234 2.83 154 153 238 3.00 131 191
BA4L 13 7.99 35 35 11 8.45 32 31
BA6L 113 4.66 126 125 113 4.81 118 130
BA7L 22 5.48 47 59 34 5.84 52 60
BB1L 13 7.99 35 35 12 8.12 33 31
BB2L 13 7.99 35 35 12 7.62 37 35
BB3L 234 2.83 154 153 143 2.87 124 144
BB4L 234 2.83 155 154 124 2.86 127 151
BA1C 12 8.35 36 36 14 8.67 38 33
BA3C 176 3.36 132 134 - - - -
BA4C 12 8.35 36 36 14 8.73 38 33
BA5R 26 7.43 52 52 43 7.45 56 49
BB1C 12 8.35 36 36 13 8.61 37 33
BB3C 176 3.36 132 134 188 3.35 118 108
BB4C 176 3.36 132 135 153 3.36 111 126
BB5R 26 7.43 52 52 47 7.44 55 50
BC2C 176 3.36 132 135 187 3.44 125 118
BD2C 12 8.35 36 36 13 8.57 41 40'''
task=load(ROOT/'tasks/A05/task.yaml');sensors={s['sensor_id']:s for s in task['agent_input']['target_conditions']['sensors']}
experiment=[];prediction=[]
for line in raw.splitlines():
    p=line.split();sid=p[0];values=[None if x=='-' else float(x) for x in p[1:]]
    for rows,v in ((prediction,values[:4]),(experiment,values[4:])):
        rows.append({'sensor_id':sid,'peak_overpressure_pa':None if v[0] is None else v[0]*1000,
            'source_arrival_time_s':None if v[1] is None else v[1]/1000,
            'total_positive_impulse_pa_s':v[2],'total_negative_impulse_magnitude_pa_s':v[3],
            'source_valid':v[0] is not None})
    if sid not in sensors:raise ValueError('unmapped_source_sensor')
if len(experiment)!=25 or len({r['sensor_id'] for r in experiment})!=25:raise ValueError('not_exactly25')
for filename,rows in (('experimental_R2.csv',experiment),('published_AUTODYN_not_experiment.csv',prediction)):
    with (out/filename).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
dump(out/'source-and-applicability.json',{'task_id':'A05','data_form':'R2 published scalars','source':source,
    'experimental_rows':25,'source_reliable_experimental_rows':24,'source_rejected_sensors':['BA3C'],
    'missing_value_policy':'Source dash denotes unreliable measurement, retained as missing; never imputed zero.',
    'metric_definitions':{'peak':'Published peak positive overpressure, Pa.',
        'arrival':'Source table ta; not automatically the evaluator threshold crossing. Independent trigger/algorithm evidence still required.',
        'positive_impulse':'Sum of every positive overpressure phase to source tend=50ms, equations3.7/3.8 printed page28. Not leading-positive-phase impulse.',
        'negative_impulse':'Published positive magnitude of summed negative phases to50ms; not signed negative integral.',
        'window_end_s':.05,'source_clock_zero_independently_verified':False},
    'FF02_definition_conflict_preserved':{'table_B2':{'peak_kPa':119,'arrival_ms':2.43,'total_positive_impulse_Pa_s':141,'negative_magnitude_Pa_s':167},
        'table_2_2':{'peak_kPa':119,'arrival_ms':2.55,'leading_positive_impulse_Pa_s':67,'leading_duration_ms':1.49},
        'policy':'Do not merge distinct impulse/arrival definitions or select whichever gives smaller prediction error.'},
    'source_model_mapping':{'pdf_page_1based':33,'printed_page':23,
        'physical_source':'0.4kg Sprangdeg m/46, about86% PETN and14% mineral oil, spherical in a glass container.',
        'published_numerical_approximation':'AUTODYN pure PETN mass0.86*0.4=0.344kg; this is an author modelling choice, not measured pure-PETN experimental mass.',
        'pure_PETN_density_kg_m3':1770,'air_density_kg_m3':1.226,'ambient_pressure_Pa':101300,
        'detonation_velocity_m_s':8300,'CJ_pressure_Pa':3.35e10,'CJ_energy_density_J_m3':1.01e10,
        'complete_blastFoam_material_model_available':False,
        'remaining':'Full JWL coefficients, initial-state mapping and ideal-gas transition/remap are not uniquely defined by Table3.2. CJ energy is not automatically initial e0.'},
    'sensor_mapping':[{'sensor_id':sid,'existing_task_sensor':sensors[sid]} for sid in sensors],
    'formal_scoring_eligible':False,'human_scientific_approval':'pending',
    'reasons':['Original A05 physical model and complete simulation window are not built.',
        'Table arrival definition and independent DAQ clock/calibration remain unresolved.',
        'R2 supports listed scalars only; it cannot supply pressure-history NRMSE or replace the confirmed R3 curve.'],
    'visual_confirmation_reused_or_requested':False,
    'original_location4_FF02_confirmation_unchanged':True,
    'source_table_visual_QA':'Native PDF page119 rendered and read against all25 transcribed rows; no user confirmation reused for this new table.',
    'source_page_evidence':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)} for n in (21,33,38,119)
        if (p:=ROOT/f'references/review/round5/source-figures/johansson-msb450-page{n}.png').exists()],
    'files':[{'path':(out/n).relative_to(ROOT).as_posix(),'sha256':sha256(out/n)} for n in ('experimental_R2.csv','published_AUTODYN_not_experiment.csv')]})
print('A05 source-defined R2:25 mapped sensors,24 source-reliable rows; formal eligible false')
