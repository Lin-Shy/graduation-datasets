"""Prepare task-specific human review, threshold and isolation evidence.

No approvals or threshold values are invented. The full private contract stays
unfrozen. This records concrete proposed rules and missing independent evidence.
"""
from __future__ import annotations

import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluator.task_loader import tasks, load, dump, sha256, safe_path

STAGES = {
    'C': {'name': 'configuration', 'rule': 'Required files and frozen physical dictionary assertions must match.'},
    'M': {'name': 'mesh', 'rule': 'Native checkMesh and actual mesh/geometry checks must both pass; source and probes must occupy the intended physical regions.'},
    'E': {'name': 'execution', 'rule': 'Independent process evidence, full original end time, complete checkpoint chain, no timeout or fatal error.'},
    'O': {'name': 'output', 'rule': 'Required final fields and all native pressure histories must cover the complete observation window.'},
    'P': {'name': 'physical', 'rule': 'Finite thermodynamically valid states, correct dimensions, source mass/support and applicable conservation laws.'},
    'N': {'name': 'gold_numeric', 'rule': 'All frozen sensors must be compared in the same units and physical time/position without optimized shifts.'},
}


def evidence(path):
    return {'path': path.relative_to(ROOT).as_posix(), 'sha256': sha256(path)}


def prepare(label='round3-contracts'):
    out = ROOT/'references/review'/label
    out.mkdir(parents=True, exist_ok=True)
    isolation_files = [ROOT/'docs'/n for n in ('isolation-receipt-v14.json', 'isolation-dynamic-v14.json',
                                              'isolation-lifecycle-v14.json', 'isolation-runtime-libraries-v14.json')]
    isolation_evidence = [evidence(p) for p in isolation_files if p.is_file()]
    rows = []
    for t in tasks():
        tid = t['id']
        c = load(ROOT/t['private_contract'])
        g = load(ROOT/t['reference']['gold_manifest'])
        p = t.get('construction_progress', {})
        blockers = list(t['unresolved'])
        special = {
            'A01': 'New completed fine mesh is sensitivity evidence, not automatic convergence; assess all probes.',
            'A02': 'IRSN/ISL cannot be mixed. Hexomax EOS/source support and sensor mapping must be verified.',
            'A03': 'Preserve R1. Source mass +1.322%, DAQ zero/baseline, repeat selection, JWLS/JWL and rigid steel assumptions require review.',
            'A04': 'R2 scalar table takes priority over R3 curve. Resolve charge mass/dimensions and trial identity first.',
            'A05': 'Figure6 location4 FF02 is a published experimental curve. Complete physical mapping/EOS before using it for Gold error.',
            'A06': 'Only target T-junction configuration4-PartB/RP83; resolve PETN mass and journal/conference equivalence.',
            'A07': 'Brittle original study and later Burrows experiments have different lineage; no substitution without semantic approval.',
            'A08': 'Structural response/illustrations cannot be used as flow pressure observations.',
            'A09': 'Only rigid wall flow loads are applicable; structural failure requires a different model.',
            'A10': 'Spatial P1 peak sensitivity remains large; time-step sensitivity cannot establish spatial convergence.',
            'B03-1': 'Floating-point alpha tolerance requires an independent error model. Also review phase-sum residual, dynamic mesh and open flux.',
            'B03-2': 'Review phase-sum residual, phase support/masses and open boundary flux on the dynamic mesh.',
            'B10-1': 'Low-density hot cells remain under Minmod. Limiter diagnostic is a distinct revision, never a silent Gold replacement.',
        }.get(tid, 'Task-specific domain, source resolution, temporal and spatial sensitivity and independent review remain necessary.')
        probes = c.get('probes', [])
        numeric = [{
            'sensor_id': s['sensor_id'], 'position_m': s.get('position_m'), 'window_s': s.get('window_s'),
            'required_metrics_proposed': ['nmse', 'peak_ape_percent'],
            'optional_metrics_pending_definition': ['nrmse_percent', 'arrival_error_s', 'impulse_ape_percent'],
            'normalization': {'nmse': 'sum((prediction-reference)^2)/sum(reference^2)',
                              'minimum_energy_pa2': None, 'near_zero_rule': 'reject unless independently justified absolute RMSE fallback is frozen'},
            'maximum': None, 'threshold_status': 'evidence_insufficient_not_frozen',
            'required_basis': ['task-matched spatial sensitivity on all sensors', 'time-step and boundary sensitivity',
                               'physical validity', 'independent scientific approval'],
            'time_shift_policy': 'No fit. A fixed documentary trigger offset may be applied only after review.',
            'sampling': 'Native peak; piecewise-linear interpolation on reference time axis for waveform error; no extrapolation.'
        } for s in probes]
        asset = t['agent_input'].get('initial_case_manifest')
        public = []
        if asset:
            manifest_path = safe_path(ROOT, asset) if isinstance(asset, str) else None
            if manifest_path and manifest_path.is_file():
                # The private parent registration may include reference metadata;
                # only its verified public file list is eligible for staging.
                for item in load(manifest_path).get('files', []):
                    actual = safe_path(ROOT, item['path'])
                    if not actual.is_file() or sha256(actual) != item['sha256']:
                        raise ValueError('public_parent_hash_mismatch:' + tid)
                    if not item['path'].startswith('public/'):
                        raise ValueError('private_parent_file_refused:' + tid)
                    public.append(item)
        public_bindings = []
        for entry in t['agent_input'].get('public_materials', []) + t['agent_input'].get('allowed_geometry_assets', []):
            rel = entry.get('path') if isinstance(entry, dict) else entry
            if isinstance(rel, str) and safe_path(ROOT, rel).is_file():
                public_bindings.append(evidence(safe_path(ROOT, rel)))
        payload = {
            'task_id': tid, 'split': t['split'], 'level': t['level'], 'review_status': 'awaiting_human_review',
            'contract_frozen': False, 'reviewer': None, 'approved_utc': None,
            'objective': t['agent_input']['instruction_zh'], 'target_conditions': t['agent_input'].get('target_conditions'),
            'contract_evidence': evidence(ROOT/t['private_contract']),
            'gold_manifest_evidence': evidence(ROOT/t['reference']['gold_manifest']),
            'observed_milestones': {k: p.get(k) for k in ('source_verified', 'reference_input_built', 'gold_generated', 'gold_validated', 'ready')},
            'proposed_required_stages': STAGES, 'numeric_threshold_review': numeric,
            'no_probe_reason': None if probes else 'Source/geometry/conditions and sensor identities are incomplete; no quantitative contract can be frozen.',
            'resource_budget': c.get('resources'), 'resource_budget_status': 'candidate_not_formally_approved',
            'experimental_reference_policy': {'priority': ['R1 raw', 'R2 published scalar tables', 'R3 calibrated experimental figures'],
                'R0': 'Task-matched numerical Gold remains independent of experimental reference tiers.',
                'no_result_based_selection': True, 'human_approved_R3_required': True},
            'isolation_binding': {'status': 'static_plan_runtime_task_binding_pending',
                'prototype_evidence': isolation_evidence, 'network': 'private loopback only; external network denied',
                'container_uid': 1000, 'effective_capabilities': [],
                'read_only_runtime': ['/data/OpenFOAM/OpenFOAM-9', '/data/OpenFOAM/blastfoam',
                                     '/data/OpenFOAM/ThirdParty-9/platforms/linux64GccDPInt32/lib/openmpi-system'],
                'public_initial_manifest': public, 'additional_public_assets': public_bindings,
                'initial_case_mode': t['agent_input']['input_mode'],
                'private_paths_never_mounted': ['references/gold', 'references/runs', 'references/contracts', 'references/experiments', 'sources'],
                'permit_tools': ['foamDictionary', 'blockMesh', 'checkMesh', 'blastFoam', 'task-reviewed initialization and geometry tools'],
                'command_plan_status': 'pending_task_review', 'runtime_receipt': None},
            'scientific_review_focus': special, 'unresolved': blockers,
            'failure_reasons': ['invalid_reference', 'configuration_mismatch', 'invalid_mesh', 'incomplete_solver_time',
                                'missing_output_or_window', 'physical_constraint_failure', 'numeric_disagreement', 'isolation_policy_failure'],
            'approval_instructions': 'Review the bound evidence and all sensor results. Record real reviewer/date and signed evidence in a new version; this file grants no approval.'}
        file = out/(tid+'.json')
        dump(file, payload)
        rows.append({'task_id': tid, 'split': t['split'], 'gold_generated': bool(p.get('gold_generated')),
            'probe_count': len(probes), 'thresholds_with_independent_basis': 0,
            'contract_frozen': False, 'scientific_review': 'pending', 'isolation_task_run': 'pending',
            'evidence': file.relative_to(ROOT).as_posix(), 'sha256': sha256(file)})
    dump(out/'index.json', {'task_count': len(rows), 'thresholds_freezable': 0, 'contract_frozen': 0, 'tasks': rows,
         'scope': 'Task-specific review packages; no independent human approval has occurred.'})
    csv_name='contract_threshold_review.csv' if label=='round3-contracts' else label+'-threshold-review.csv'
    with (ROOT/'docs'/csv_name).open('w', encoding='utf8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print({'review_packages': len(rows), 'thresholds_freezable': 0, 'human_approved': 0})


if __name__ == '__main__':
    prepare()
