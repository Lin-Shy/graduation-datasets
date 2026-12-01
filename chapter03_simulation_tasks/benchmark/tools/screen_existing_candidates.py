"""Screen archived candidates without running models, solvers, or old report writers.

Writes only docs/screening_20261105.{json,csv}. --check verifies those outputs.
Selection is an operator proposal, independent of historical release status.
"""
import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parents[2]
PREFIX = ROOT / 'docs/screening_20261105'
GROUPS = {
    'priority_source_review': ['A03', 'A05', 'A02'],
    'retain_engineering_assets': ['B01-1', 'B01-2', 'B06-1', 'B06-2'],
    'defer_reference_qualification': ['A01', 'A10', 'B07-1', 'B07-2', 'B10-2'],
    'defer_model_or_incomplete': ['B02-1', 'B02-2', 'B03-1', 'B03-2',
        'B04-1', 'B04-2', 'B05-1', 'B05-2', 'B08-1', 'B08-2',
        'B09-1', 'B09-2', 'B10-1'],
    'defer_missing_conditions': ['A04', 'A06', 'A07', 'A08', 'A09'],
}


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def run(check=False):
    sources = {}
    expected = {}
    invalid = []

    def read(path):
        sources[path.relative_to(WORKSPACE).as_posix()] = digest(path)
        return json.loads(path.read_text(encoding='utf-8'))

    def evidence(value):
        if isinstance(value, dict):
            if isinstance(value.get('path'), str) and value.get('sha256'):
                path = (ROOT / value['path']).resolve()
                if not path.is_relative_to(ROOT):
                    invalid.append(value['path'])
                else:
                    expected.setdefault(path, set()).add(value['sha256'])
            for v in value.values():
                evidence(v)
        elif isinstance(value, list):
            for v in value:
                evidence(v)

    summary = read(ROOT / 'references/review/round6/delivery-summary.json')
    recount = read(ROOT / 'references/review/round6/gold-recount.json')
    temperatures = read(ROOT / 'references/review/round6/temperature/index.json')
    temp_by_id = {r['task_id']: r for r in temperatures['tasks']}
    count_by_id = {r['task_id']: r for r in recount['rows']}
    evidence(temperatures)
    evidence(read(ROOT / 'references/experiments/mendeley-zv7y78twd9-v2/download_manifest.json'))
    for name in ['A04', 'A07']:
        evidence(read(ROOT / f'references/review/round6/author-candidates/{name}.json'))
    sample = read(ROOT / 'development_samples/b01_2_e2e_20261102/private/status.json')
    reverse = {i: g for g, ids in GROUPS.items() for i in ids}
    assert len(reverse) == sum(map(len, GROUPS.values())) == 30
    rows = []
    for path in sorted((ROOT / 'tasks').glob('*/task.yaml')):
        task = read(path)
        i = task['id']
        packet = read(ROOT / f'references/review/round6/tasks/{i}.json')
        evidence(packet)
        gold = read(ROOT / task['reference']['gold_manifest'])
        evidence(gold)  # Includes registered native output bindings, not just summaries.
        reference = count_by_id[i]
        evidence(reference)
        if reference.get('run_receipt'):
            rp = ROOT / reference['run_receipt']['path']
            receipt = read(rp)
            for command in receipt.get('commands', []):
                lp = rp.parent / f'{i}-logs' / Path(command['log']).name
                expected.setdefault(lp.resolve(), set()).add(command['sha256'])
        checks = {k: v['status'] for k, v in packet['objective_checks'].items()}
        conditions = task['agent_input'].get('target_conditions') or {}
        rows.append({
            'task_id': i, 'name': task['name'], 'screening_group': reverse[i],
            'selected_for_first_release': False,
            'source_family_id': task.get('source_family_id'),
            'construction_family_id': task.get('construction_family_id'),
            'historical_split': task['split'], 'new_split': 'not_assigned',
            'input_built': task['construction_progress'].get('reference_input_built', False),
            'input_completeness': 'specified_input_built' if conditions and
                task['construction_progress'].get('reference_input_built') else 'incomplete',
            'reference_form': task['reference']['experimental_available_form'],
            'complete_archived_candidate': reference['complete_task_matched_candidate'],
            'manifest_end_time_s': conditions.get('end_time_s'),
            'archived_target_time_s': reference.get('target_time_s'),
            'repeatability_evidence': checks['repeatability'],
            'thermodynamics_evidence': checks['thermodynamics_and_conservation'],
            'common_C4_transport_risk': packet.get('common_C4_transport_risk', False),
            'direct_nonpositive_T_early_screen': temp_by_id[i]['nonpositive_T_early_screen'],
            'development_nonpositive_T_stop': i == 'B01-2' and
                sample['agent_execution_status'] == 'model_anomaly_stop',
            'maximum_saved_T_K': temp_by_id[i]['maximum_saved_T_K'],
            'objective_checks': checks,
            'scientific_review_ready': packet['scientific_review_ready'],
            'historical_ready': task['status'] == 'ready',
            'next_evidence_archived': packet['next_evidence'],
            'technical_blockers': packet['technical_blockers'],
            'evidence_packet': f'references/review/round6/tasks/{i}.json',
        })
    assert {r['task_id'] for r in rows} == set(reverse)

    errors = []
    audit = []
    for path, hashes in sorted(expected.items()):
        actual = digest(path) if path.is_file() else None
        ok = actual is not None and hashes == {actual}
        entry = {'path': path.relative_to(ROOT).as_posix(),
                 'expected_sha256': sorted(hashes), 'actual_sha256': actual, 'passed': ok}
        audit.append(entry)
        if not ok:
            errors.append(entry)
    assert not invalid, invalid
    # Reading and checking this selection must not edit any source or frozen asset.
    changed = [p for p, h in sources.items() if digest(WORKSPACE / p) != h]
    assert not changed, changed
    historical_dir = WORKSPACE / 'graduation-experiment-results/chapter3_end_to_end_evaluation/data'
    tutorials = read(historical_dir / 'chapter3_tutorial_modification_benchmark.json')
    smoke = read(historical_dir / 'e2e_agent_benchmark_cases_expanded.json')
    result = {
        'screening_date': '2026-11-05', 'timezone': 'Asia/Shanghai',
        'scope': 'Offline screening of existing chapter3 candidates; no new solver, model or remote calls.',
        'method': 'Current task manifests plus round6 objective packets, native Gold bindings, source receipts and November2 development stop. Hash identity is not scientific validation.',
        'selected_for_first_release': [],
        'priority_source_review_order': GROUPS['priority_source_review'],
        'group_counts': dict(Counter(r['screening_group'] for r in rows)),
        'counts': {'screened': len(rows), 'inputs_built': sum(r['input_built'] for r in rows),
            'complete_archived_candidates': sum(r['complete_archived_candidate'] for r in rows),
            'scientific_review_ready': sum(r['scientific_review_ready'] for r in rows),
            'common_C4_transport_risk': len(summary['common_C4_transport_risk_ids']),
            'historical_ready': sum(r['historical_ready'] for r in rows),
            'selected': 0},
        'historical_inventory': {'tutorial_tasks': len(tutorials),
            'execution_tiers': dict(Counter(t['execution_tier'] for t in tutorials)),
            'tutorial_families': len({t['source_tutorial_relative'] for t in tutorials}),
            'expanded_smoke_prompts': len(smoke['cases']),
            'disposition': 'Historical identities retained; no prompt or old Agent score promoted to a validated end-to-end reference.'},
        'important_boundaries': [
            'The three priorities are source-review prospects, not runnable or qualified selections.',
            'No all-stage model pass is inferred from positive saved temperatures or successful solver exit.',
            'The author-c4-cartesian-20261022 family has development exposure through B01-2; old Test labels cannot certify unseen testing.',
            'A03 manifest and authenticated run target are 0.004s; the archived next-evidence text still says 2ms. Historical text is preserved and the discrepancy is flagged.',
            'No solver repair, model revision, tolerance relaxation, rerun, or readiness promotion is authorized by this screening.'
        ],
        'tasks': rows,
        'integrity': {'distinct_bound_files': len(audit), 'hash_errors': errors,
            'read_source_files_unchanged': not changed,
            'files': audit},
        'source_snapshot': [{'path': p, 'sha256': h} for p, h in sorted(sources.items())],
    }
    payload = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    stream = io.StringIO(newline='')
    flat_keys = [k for k in rows[0] if k not in ('objective_checks', 'technical_blockers')]
    writer = csv.DictWriter(stream, fieldnames=flat_keys, lineterminator='\n')
    writer.writeheader()
    writer.writerows({k: r[k] for k in flat_keys} for r in rows)
    for extension, value in [('json', payload), ('csv', stream.getvalue())]:
        path = PREFIX.with_suffix('.' + extension)
        if check:
            assert path.read_text(encoding='utf-8-sig') == value, str(path)
        else:
            path.write_text(value, encoding='utf-8-sig' if extension == 'csv' else 'utf-8')
    print(json.dumps({'counts': result['counts'], 'groups': result['group_counts'],
        'bound_files_checked': len(audit), 'hash_errors': len(errors),
        'outputs_match': check}, ensure_ascii=False))
    return 1 if errors else 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    raise SystemExit(run(parser.parse_args().check))
