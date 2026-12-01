"""Retain confirmed digitization versions while auditing scoring applicability."""
from pathlib import Path
from datetime import datetime,timezone
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256,tasks
from evaluator.experimental_reference import experimental_applicability_issues
def proof(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)}
out=ROOT/'references/review/round5';rows=[]
specs=[('A02','gavart_IRSN027_figure16'),('A04','gajewski_day1_B1_trial2'),('A05','johansson_location4_FF02')]
for tid,name in specs:
    folder=ROOT/'references/experiments/round3-digitization'/name
    confirmation=folder/'visual_review_user_confirmation.json';task=load(ROOT/f'tasks/{tid}/task.yaml')
    row={'task_id':tid,'asset_id':name,'existing_user_confirmation':proof(confirmation),
        'confirmation_record':load(confirmation),'new_visual_review_requested':False,
        'exact_asset_files':[proof(folder/n) for n in ('source_metadata.json','extraction_provenance.json',
            'digitized_scalars.csv' if tid=='A02' else 'digitized_curve.csv')],
        'condition_mapping':task['agent_input']['target_conditions'],'formal_experimental_scoring_eligible':False}
    if tid=='A02':
        row.update(available_quantity='Figure16 dimensionless pressure-ratio scalar; not a pressure history',
            verified_pressure_definition='Printed page293 equation3 defines Pmax as peak overpressure and Patm as ambient absolute pressure; Figure16 uses the same ratio.',
            relative_geometry_and_sensor_map=proof(ROOT/'references/construction/20261025-a02-relative-geometry/geometry-and-sensor-evidence.json'),
            remaining=['The pressure-ratio definition is now source-verified, but the same-test numerical Patm value is not reported; no conversion to Pa.',
                       'Hexomax EOS/density, stand height, hemispherical source dimensions and global sensor map are incomplete.'],
            forbidden=['assign an assumed 1 bar denominator','derive arrival/impulse/NRMSE from pressure-ratio points'])
    elif tid=='A04':
        volume=.005*.0025*.010
        row.update(available_quantity='Published R2 scalar peaks/arrival/impulse and a local R3 visible B1 trial2 curve segment',
            source_consistency={'mass_kg':.2,'printed_dimensions_m':[.005,.0025,.010],
                                'implied_density_kg_m3':.2/volume,'independent_dimension_correction_evidence':None},
            author_candidate='references/construction/20261025-advanced-author-candidates/A04-inspired-author-v1-build.json',
            remaining=['Resolve original TNT brick dimensions/material representation without relabelling spherical C4 author candidate as TNT data.',
                       'Confirm complete experimental sensor coordinate transform, DAQ zero, arrival and impulse definitions/window.'],
            forbidden=['replace the original A04 task with the inspired candidate','use the local visible curve as a complete positive phase'])
    else:
        sensors=task['agent_input']['target_conditions']['sensors']
        row.update(available_quantity='Location4 FF02 confirmed native R3 curve plus new TableB.2 shot10 R2 scalars:25 mapped sensors,24 source-reliable rows',
            new_source_table=proof(ROOT/'references/experiments/round5-johansson-msb450-shot10/source-and-applicability.json'),
            selected_sensor=next(s for s in sensors if s['sensor_id']=='FF02'),
            peak_identities={'native_curve_peak_kPa':119.1007,'published_table_peak_kPa':119.,'resampled_peak_kPa':113.0358,
                             'policy':'Native/published/resampled remain distinct. Select matched published scalar first, not the smallest error.'},
            verified_mapping='Official extended report printed page23 uses0.344kg purePETN as an author approximation to0.4kg m/46. TableB.2 shot10 uses location4 and tend50ms; not a complete blastFoam material model.',
            remaining=['Reproduce declared JWL/ideal-gas remap and initial-state model; author purePETN approximation differs from physical m/46 source.',
                       'Verify independent trigger clock and table arrival algorithm; preserve leading-phase67Pa-s versus total-positive141Pa-s at FF02.'],
            forbidden=['reuse the user confirmation for locations1-3','replace native peak by a resampled peak'])
    rows.append(row)
dump(out/'experimental-applicability.json',{'captured_utc':datetime.now(timezone.utc).isoformat(),'assets':rows,
    'visual_confirmed_assets':3,'newly_formal_scoreable_assets':0,
    'definitions':'Visual confirmation, physical applicability and formal scientific approval are independent records.'})
alltasks=tasks();dev=[t for t in alltasks if t['split']=='dev'];test=[t for t in alltasks if t['split']=='test']
shared=sorted({t['source_family_id'] for t in dev}&{t['source_family_id'] for t in test})
private_candidates=[{'candidate_id':tid+'-inspired-author-v1',
    'experimental_context_family':next(t['source_family_id'] for t in alltasks if t['id']==tid),
    'actual_construction_family':'author-c4-cartesian-20261022',
    'original_task_split':next(t['split'] for t in alltasks if t['id']==tid),
    'official_task_replacement':False,'public_model_input':False,
    'eligible_for_dev_training_or_formal_evaluation':False,
    'leakage_note':'A04 author candidate shares the Test Cartesian-C4 construction family. It must remain private construction evidence, not be promoted into Dev under its experimental-paper family label.' if tid=='A04' else
                   'Shares the existing Test Cartesian-C4 construction family; not the original Brittle experimental family. No Dev exposure.'} for tid in ('A04','A07')]
dump(out/'split-and-dev-usability.json',{'dev_ids':[t['id'] for t in dev],'test_ids':[t['id'] for t in test],
    'family_overlap':shared,'family_leakage_passed':not shared,'official_assignment_unchanged':True,
    'complete_dev_candidates':[t['id'] for t in dev if t['construction_progress']['gold_generated']],
    'formal_ready_dev':[t['id'] for t in dev if t.get('status')=='ready'],
    'advanced_dev_complete_candidates':[t['id'] for t in dev if t['level']=='advanced' and t['construction_progress']['gold_generated']],
    'private_author_candidates':private_candidates,
    'usability':'Engineering preflight only. Dev has no complete Advanced Gold and no formally ready task; it cannot yet support a formal balanced end-to-end Agent benchmark.',
    'test_results_used_for_model_or_task_tuning':False,'agent_experiments_executed':0,
    'split_file_hashes':[proof(ROOT/'splits/dev.txt'),proof(ROOT/'splits/test.txt'),proof(ROOT/'splits/construction_family_revision_20261022.json')]})
print('preserved three review decisions; formal newly scoreable 0; split family overlap',shared)
