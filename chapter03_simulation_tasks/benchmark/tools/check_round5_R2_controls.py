"""Actual newly acquired source-table rejection controls, never Agent scores."""
from pathlib import Path
import argparse,csv,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.experimental_reference import compare_reference
def main():
    p=argparse.ArgumentParser();p.add_argument('--output-directory',type=Path,default=ROOT/'docs/validation/round5-R2-controls');a=p.parse_args();a.output_directory.mkdir(parents=True,exist_ok=True)
    base=ROOT/'references/experiments/round5-johansson-msb450-shot10';evidence=base/'source-and-applicability.json'
    task=load(ROOT/'tasks/A05/task.yaml');sensors={s['sensor_id']:s for s in task['agent_input']['target_conditions']['sensors']}
    files=[{'path':evidence.relative_to(ROOT).as_posix(),'sha256':sha256(evidence)}];rows=[]
    with (base/'experimental_R2.csv').open(encoding='utf8',newline='') as f:
        for scalar in csv.DictReader(f):
            sensor=sensors[scalar['sensor_id']];valid=scalar['source_valid']=='True'
            ref={'data_tier':'R2','condition_id':'A05-published-shot10-location4-m46-0.4kg','sensor_id':scalar['sensor_id'],
                'position_m':sensor['position_m'],'sampling_kind':'wall_flush_static',
                'normal':sensor['normal_from_solid_to_fluid'],'coordinate_system':'source-relative SI m','pressure_definition':'gauge_static',
                'observations':[{'quantity':'peak_overpressure','value':float(scalar['peak_overpressure_pa']) if valid else None,'unit':'Pa'},
                    {'quantity':'positive_impulse','value':float(scalar['total_positive_impulse_pa_s']) if valid else None,'unit':'Pa s',
                     'definition':'integral_max_overpressure_zero_over_window','window_s':[0,.05]},
                    {'quantity':'arrival_time','value':float(scalar['source_arrival_time_s']) if valid else None,'unit':'s',
                     'definition':'published_ta_algorithm_not_yet_verified'}],
                'experimental_applicability':{'condition_id':'A05-published-shot10-location4-m46-0.4kg','sensor_id':scalar['sensor_id'],
                    'physical_match':{'status':'pending','definition':'No complete same-condition CFD model has been built. Physical m/46 source and author purePETN approximation remain distinct.','files':files},
                    'sensor_mapping':{'status':'pending','definition':'Source IDs match existing25-sensor transcription; complete same-condition numerical field/probe mapping remains unbuilt.','files':files},
                    'pressure_basis':{'status':'verified','definition':'Published positive overpressure, kPa converted exactly toPa; source TableB.2.','files':files},
                    'time_basis':{'status':'pending','definition':'Source50ms end is known; independent trigger and table arrival algorithm are not verified.','files':files}}}
            result=compare_reference(ref,{}, {'window_s':[0,.05],'impulse_window_s':[0,.05]},comparison_kind='gold_vs_experiment',root=ROOT)
            passed=result['status']=='not_evaluable' and not result['formal_scoring_eligible'] and result['metrics']=={} and 'unverified_experimental_physical_match' in result['reasons'] and 'unverified_experimental_time_basis' in result['reasons']
            dump(a.output_directory/(scalar['sensor_id']+'-reference.json'),ref);dump(a.output_directory/(scalar['sensor_id']+'-result.json'),result)
            rows.append({'sensor_id':scalar['sensor_id'],'source_reliable':valid,'passed_rejection_control':passed,'result':result})
    report={'passed':len(rows)==25 and all(r['passed_rejection_control'] for r in rows),'controls':rows,
        'source_reliable_rows':sum(r['source_reliable'] for r in rows),'formal_experimental_scores_generated':0,'agent_experiments':0,
        'scope':'Actual source R2 applicability rejection controls; no synthetic measurement, Agent output or scientific approval.'}
    dump(a.output_directory/'report.json',report);print('actual R2 controls',len(rows),'passed',report['passed']);return 0 if report['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
