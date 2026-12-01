"""Verify operator checkpoint lineage against immutable inputs and prior output.

This authenticates construction evidence only, not an Agent execution receipt.
"""
from pathlib import Path
import hashlib
import json
from .task_loader import load, sha256, safe_path


def input_identity(build):
    return hashlib.sha256(json.dumps(build['input_files'],sort_keys=True).encode()).hexdigest()


def verify_operator_restart(case, original_build, previous_case, _seen=None):
    _seen=set() if _seen is None else _seen
    identity=str(case.resolve())
    if identity in _seen or len(_seen)>16:return ['restart_ancestry_cycle_or_depth']
    _seen.add(identity)
    errors=[]
    if case.name != previous_case.name:
        errors.append('restart_task_name_mismatch')
    current=load(case.parent/(case.name+'-build.json'))
    previous=load(previous_case.parent/(previous_case.name+'-build.json'))
    receipt=previous_case.parent/(previous_case.name+'-run.json')
    run=load(receipt);restart=current.get('restart',{})
    if not run.get('completed_utc') or run.get('solver_completed'):
        errors.append('restart_predecessor_not_ended_incomplete')
    if restart.get('original_run_receipt_sha256') != sha256(receipt):
        errors.append('restart_predecessor_receipt_hash')
    if restart.get('original_build_sha256') != sha256(previous_case.parent/(previous_case.name+'-build.json')):
        errors.append('restart_predecessor_build_hash')
    expected=input_identity(original_build)
    prior=previous.get('restart')
    if prior:
        try:
            parts=Path(prior['original_case']).as_posix().split('/continuation-',1)[1].split('/')
            if len(parts)!=2 or any(p in ('','.','..') for p in parts):raise ValueError('unsafe_ancestor')
            ancestor=previous_case.parent.parent/parts[0]/parts[1]
            errors.extend('ancestor:'+e for e in verify_operator_restart(previous_case,original_build,ancestor,_seen))
        except (KeyError,IndexError,OSError,ValueError) as error:errors.append('restart_ancestor_unverified:'+str(error))
    if (not prior and input_identity(previous) != expected) or restart.get('original_physical_input_identity_sha256') != expected:
        errors.append('restart_original_input_identity')
    for key in ('source','probes_m','end_time_s','baseline_pa'):
        if current.get(key) != previous.get(key) or previous.get(key) != original_build.get(key):
            errors.append('restart_physical_condition_changed:'+key)
    original_files={r['path']:r['sha256'] for r in original_build['input_files']}
    previous_outputs={r['path']:r['sha256'] for r in run['output_files']}
    for directory in ('system','constant'):
        for actual in safe_path(case,directory).rglob('*'):
            if not actual.is_file():
                continue
            relative=actual.relative_to(case).as_posix()
            if relative=='system/controlDict':
                continue
            expected_digest=original_files.get(relative,previous_outputs.get(relative))
            if expected_digest is None or sha256(actual)!=expected_digest:
                errors.append('restart_added_or_changed_runtime_input:'+relative)
    for path,digest in original_files.items():
        if not path.startswith(('system/','constant/')):
            continue
        actual=safe_path(case,path)
        if path == 'system/controlDict':
            text=safe_path(previous_case,path).read_text()
            if (not prior and text.count('startFrom startTime;') != 1) or actual.read_text() != text.replace('startFrom startTime;','startFrom latestTime;'):
                errors.append('restart_control_change_not_start_mode_only')
            if not prior and sha256(safe_path(previous_case,path)) != digest:
                errors.append('restart_predecessor_control_changed')
        elif not actual.is_file() or sha256(actual) != digest:
            errors.append('restart_original_dictionary_changed:'+path)
    checkpoint=restart.get('checkpoint_directory')
    try:
        if float(checkpoint) != restart['checkpoint_time_s'] or float(checkpoint) >= current['end_time_s']:
            errors.append('invalid_restart_checkpoint')
        outputs={r['path']:r['sha256'] for r in run['output_files']}
        retained=[path for path in outputs if path.startswith('0/') or path.startswith(checkpoint+'/')]
        if not any(path.startswith(checkpoint+'/') for path in retained):
            errors.append('checkpoint_missing_from_prior_output_manifest')
        for path in retained:
            actual=safe_path(case,path)
            if not actual.is_file() or sha256(actual) != outputs[path]:
                errors.append('restart_checkpoint_or_initial_hash:'+path)
        prefix=safe_path(case,restart['previous_probe_path'])
        if prior:
            from tools.native_restart_prefix import join_native_prefix
            sources=restart.get('prefix_sources',[])
            expected_sources=[(prior['previous_probe_path'],None,prior['checkpoint_time_s']),
                              (prior['resumed_probe_path'],prior['checkpoint_time_s'],restart['checkpoint_time_s'])]
            if [(r.get('path'),r.get('lower_exclusive_s'),r.get('upper_inclusive_s')) for r in sources]!=expected_sources:
                errors.append('restart_prefix_sources_mismatch')
            else:
                parts=[]
                for row in sources:
                    path=safe_path(previous_case,row['path'])
                    if sha256(path)!=outputs.get(row['path']) or row.get('sha256')!=sha256(path):errors.append('restart_prefix_component_hash')
                    parts.append((path.read_text(),row['lower_exclusive_s'],row['upper_inclusive_s']))
                if prefix.read_text()!=join_native_prefix(parts):errors.append('restart_joined_prefix_changed')
            if restart.get('predecessor_restart')!=prior:errors.append('restart_ancestry_record_changed')
        elif sha256(prefix) != outputs.get('postProcessing/probes/0/p'):
            errors.append('restart_prefix_hash')
        if sha256(case.parent/(case.name+'-restart-origin.json')) != sha256(receipt):
            errors.append('restart_embedded_predecessor_receipt_hash')
    except (ValueError, OSError, KeyError, TypeError) as error:
        errors.append('restart_lineage:'+str(error))
    return errors
