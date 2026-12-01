"""Prepare private, unfrozen per-task feature-review packets from existing assets.

No scoring or solver/model calls. Only writes references/review/feature_mape_20261105
task packets and index.json. --check checks reproducibility without writing.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'references/review/feature_mape_20261105'


def build(check=False):
    snapshot = {}

    def bind(path):
        path = ROOT / path
        h = hashlib.sha256(path.read_bytes()).hexdigest()
        record = {'path': path.relative_to(ROOT).as_posix(), 'sha256': h}
        snapshot[record['path']] = h
        return record

    def load(path):
        bind(path)
        return json.loads((ROOT / path).read_text(encoding='utf-8'))

    def table(path):
        bind(path)
        with (ROOT / path).open(encoding='utf-8-sig', newline='') as f:
            return list(csv.DictReader(f))

    def save(path, value):
        text = json.dumps(value, ensure_ascii=False, indent=2) + '\n'
        if check:
            assert path.read_text(encoding='utf-8') == text, path
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding='utf-8')

    policy = load('references/review/feature_mape_20261105/policy.json')
    assert policy['frozen'] is False and policy['status'] == 'pending_freeze'
    screened = load('docs/screening_20261105.json')
    index = []
    for row in screened['tasks']:
        i = row['task_id']
        task = load(f'tasks/{i}/task.yaml')
        contract = load(task['private_contract'])
        technical = load(row['evidence_packet'])
        packet = {
            'task_id': i, 'name': task['name'], 'date': '2026-11-05',
            'status': 'pending_individual_review', 'frozen': False,
            'policy': bind('references/review/feature_mape_20261105/policy.json'),
            'human_judgment_scope': policy['human_judgment'],
            'per_task_conditions_approved': False,
            'per_task_reference_matching_approved': False,
            'gold_approved': False, 'ready': False,
            'prior_screening_group': row['screening_group'],
            'full_history_required_for_admission': False,
            'full_history_missing_is_not_a_blocker': True,
            'legacy_task': bind(f'tasks/{i}/task.yaml'),
            'legacy_contract': bind(task['private_contract']),
            'legacy_technical_evidence': bind(row['evidence_packet']),
            'legacy_conditions': task['agent_input'].get('target_conditions'),
            'legacy_delivery_requirements': task['agent_input']['required_deliverables'],
            'legacy_sensors_for_review': contract.get('probes', []),
            'comparison_set_frozen': False,
            'candidate_reference_sets': [],
            'mandatory_metrics': None,
            'required_delivery_sensors': None,
            'near_zero_thresholds_and_fallbacks': None,
            'feature_algorithms_and_windows': None,
            'source_repetition_aggregation': None,
            'matching_review': {k: 'pending' for k in policy['matching_required_before_scoring']},
            'known_technical_blockers_retained': technical['technical_blockers'],
            'legacy_evidence_gate_applied_automatically': False,
            'legacy_blockers_require_feature_policy_reclassification': True,
            'legacy_next_evidence': technical['next_evidence'],
            'known_development_model_stop': row['development_nonpositive_T_stop'],
            'feature_scores': None, 'completion_pass': None, 'overall_success': None,
            'legacy_scorer_modified': False,
        }
        if i == 'A02':
            p = 'references/experiments/round3-digitization/gavart_IRSN027_figure16/'
            packet['candidate_reference_sets'] = [{
                'identity': 'Gavart2023/Fig16/IRSN/0.27m',
                'data': bind(p + 'digitized_scalars.csv'),
                'source': bind(p + 'source_metadata.json'),
                'candidate_rows': table(p + 'digitized_scalars.csv'),
                'proposed_metric': 'peak_overpressure_APE_or_MAPE_after_normalization_review',
                'all_five_angles_proposed': True,
                'pressure_definition': 'CSV field peak_overpressure_over_ambient; dimensionless',
                'normalization_approval': 'pending; no guessed Patm or conversion to Pa',
                'arrival_reference': 'not_provided_not_required_by_default',
                'full_history': 'not_required_for_peak_only_review',
                'matching_approved': False,
            }]
        elif i == 'A03':
            p = 'references/experiments/mendeley-zv7y78twd9-v2/'
            meta = load(p + 'experiment_metadata.yaml')
            mapping = load(p + 'mapping.yaml')
            packet['candidate_reference_sets'] = [{
                'identity': meta['condition_id'],
                'metadata': bind(p + 'experiment_metadata.yaml'),
                'mapping': bind(p + 'mapping.yaml'),
                'raw_data_receipt': bind(p + 'download_manifest.json'),
                'candidate_sensors': mapping['sensors'],
                'primary_trial_from_existing_metadata': meta['primary_trial'],
                'uncertainty_trials_from_existing_metadata': meta['uncertainty_trials'],
                'excluded_trial_from_existing_metadata': meta['excluded_trial'],
                'trial_policy_frozen': False,
                'proposed_metrics': ['peak_overpressure', 'arrival_time_if_zero_and_algorithm_verified'],
                'reference_feature_values': None,
                'reason_values_pending': 'No feature extraction from raw data before pressure baseline, zero and observation windows are fixed.',
                'matching_approved': False,
            }]
        elif i == 'A05':
            p = 'references/experiments/round5-johansson-msb450-shot10/'
            source = load(p + 'source-and-applicability.json')
            values = table(p + 'experimental_R2.csv')
            packet['candidate_reference_sets'] = [{
                'identity': 'Johansson/MSB450/TableB.2/shot10/location4',
                'source': bind(p + 'source-and-applicability.json'),
                'data': bind(p + 'experimental_R2.csv'),
                'candidate_rows': values,
                'candidate_sensor_mapping': source['sensor_mapping'],
                'proposed_peak_MAPE_sensors': [v['sensor_id'] for v in values if v['source_valid'] == 'True'],
                'proposed_arrival_MAPE_sensors_if_clock_verified': [v['sensor_id'] for v in values if v['source_valid'] == 'True'],
                'source_based_pre_result_exclusion': source['source_rejected_sensors'],
                'exclusion_reason': 'Published source marks unreliable measurement; retained as missing, never zero.',
                'all_delivery_sensors_proposed': [v['sensor_id'] for v in values],
                'delivery_and_error_sets_must_be_frozen_separately': True,
                'definition_conflict': source['FF02_definition_conflict_preserved'],
                'original_15_row_table_alternative_not_merged': bind('references/experiments/johansson-2007/location4_table2.csv'),
                'source_set_selection': 'proposed_only; publication, trial and pressure/time definitions require individual approval before freezing',
                'full_history': 'supplementary_only; no synthetic history from scalar table',
                'matching_approved': False,
            }]
        else:
            packet['reference_selection_status'] = 'pending; no unmatched experiment or unvalidated numerical Gold promoted'
        save(OUT / f'tasks/{i}.json', packet)
        index.append({'task_id': i, 'name': task['name'], 'packet': f'tasks/{i}.json',
            'status': packet['status'], 'reference_sets_prepared': len(packet['candidate_reference_sets']),
            'ready': False, 'gold_approved': False})
    assert len(index) == 30
    assert all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h for p, h in snapshot.items())
    result = {'policy_id': policy['policy_id'], 'status': 'pending_freeze',
        'per_task_packets': 30, 'priority_source_review': ['A03', 'A05', 'A02'],
        'detailed_scalar_or_raw_reference_packets': 3,
        'new_gold_approvals': 0, 'new_ready_tasks': 0, 'scores_computed': 0,
        'existing_source_files_unchanged': True,
        'tasks': index,
        'source_snapshot': [{'path': p, 'sha256': h} for p, h in sorted(snapshot.items())]}
    save(OUT / 'index.json', result)
    print(json.dumps({k: v for k, v in result.items() if k not in ('tasks', 'source_snapshot')}, ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    build(parser.parse_args().check)
