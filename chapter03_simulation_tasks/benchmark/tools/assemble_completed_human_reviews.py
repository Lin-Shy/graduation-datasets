"""Assemble existing evidence after native completion; never dispatch or admit a case."""
import argparse
import datetime
import hashlib
import json
import msvcrt
import os
from pathlib import Path
import subprocess
import sys
import time


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.tmp-' + str(os.getpid()))
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    temp.replace(path)


def inspect_container(cid):
    result = subprocess.run(['docker', 'inspect', cid], capture_output=True, text=True,
                            encoding='utf8', errors='replace', timeout=45)
    assert result.returncode == 0, result.stderr[-1000:]
    obj = json.loads(result.stdout)[0]
    assert obj['Id'] == cid
    state = obj['State']
    assert state['Status'] == 'exited' and not state['Running'] and state['Pid'] == 0
    assert state['ExitCode'] == 0 and not state['OOMKilled'] and not state['Error']
    return {'container_id': cid, 'state': state}


def readiness(job):
    # Wait for all collector manifests before inspecting or invoking any builder.
    required = [Path(gate['native']) / suffix for gate in job['native_gates'] for suffix in
                ['collection_receipt.json', 'evidence/run.json', 'evidence/terminal_archive_manifest.json',
                 'review-output/review.json', 'review-output/output_manifest.json']]
    if not all(path.is_file() for path in required):
        return {'state': 'awaiting_verified_full_window_collection'}
    proofs = []
    for gate in job['native_gates']:
        folder = Path(gate['native'])
        collection = read(folder / 'collection_receipt.json')
        receipt = read(folder / 'evidence/run.json')
        report = read(folder / 'review-output/review.json')
        assert collection['physical_container_id'] == gate['physical_container_id']
        assert collection['case_id'] == receipt['case_id'] == report['case_id'] == gate['case_id']
        assert collection['original_frozen_specification_sha256'] == receipt['specification_sha256'] == gate['specification_sha256']
        if not (receipt.get('finished_at') and receipt.get('completed') and not receipt.get('health_failure')
                and not receipt.get('stop_reason') and report['task_completion_pass']):
            return {'state': 'terminal_incomplete_requires_review_no_assembly', 'native': str(folder)}
        assert receipt['observed_time_s'] == gate['end_time_s']
        assert report['required_sensor_count'] == report['full_window_sensor_count'] == gate['sensor_count']
        assert report['model_match_approved'] is False and report['Gold_approved'] is False
        assert sha(folder / 'evidence/specification.json') == gate['specification_sha256']
        assert sha(folder / 'evidence/terminal_archive_manifest.json') == report['terminal_manifest_sha256']
        physical = inspect_container(gate['physical_container_id'])
        archive = inspect_container(collection['archive_container_id'])
        proofs.append({'native': str(folder), 'collection_receipt_sha256': sha(folder / 'collection_receipt.json'),
                       'physical_container': physical, 'archive_container': archive})
    return {'state': 'eligible_for_assembly', 'actual_terminal_gates': proofs}


def step(job, status, work):
    if status.get('state') in ['assembled_requires_visual_review', 'assembly_failed_requires_review',
                              'terminal_incomplete_requires_review_no_assembly']:
        return
    gate = readiness(job)
    status.update(gate)
    if gate['state'] != 'eligible_for_assembly':
        return
    builder, output = Path(job['builder']), Path(job['output'])
    assert sha(builder) == job['builder_sha256'], 'Assembly source changed; explicit re-preparation required'
    assert not (output / 'index.html').exists() and not (output / 'review_manifest.json').exists(), 'Existing derived result refused'
    save(work / (job['key'] + '-assembly-gates.json'), {'at_UTC': utc(), 'gate': gate,
        'builder_sha256': sha(builder), 'scope': 'existing evidence assembly, no physical dispatch'})
    result = subprocess.run([sys.executable, str(builder)], cwd=output, capture_output=True,
                            text=True, encoding='utf8', errors='replace', timeout=600)
    (work / (job['key'] + '-builder.stdout.log')).write_text(result.stdout, encoding='utf8')
    (work / (job['key'] + '-builder.stderr.log')).write_text(result.stderr, encoding='utf8')
    if result.returncode:
        status.update(state='assembly_failed_requires_review', returncode=result.returncode,
                      last_error=result.stderr[-2000:] or result.stdout[-2000:])
        return
    assert (output / 'index.html').is_file() and (output / 'review_manifest.json').is_file()
    for row in read(output / 'review_manifest.json')['files']:
        assert sha(output / row['path']) == row['sha256']
    status.update(state='assembled_requires_visual_review', assembled_at_UTC=utc(),
        output=str(output / 'index.html'), review_manifest_sha256=sha(output / 'review_manifest.json'),
        builder_stdout=result.stdout[-3000:], human_or_Gold_approval=False, last_error=None)
    save(output / 'assembly_execution_receipt.json', {'assembled_at_UTC': status['assembled_at_UTC'],
        'scope': 'automatically assembled existing verified native and source evidence, pending assistant visual QA and human review',
        'controller_configuration': str(work / 'configuration.json'), 'builder_sha256': job['builder_sha256'],
        'review_manifest_sha256': status['review_manifest_sha256'], 'actual_terminal_gates': gate['actual_terminal_gates'],
        'solver_or_input_or_reference_or_scorer_modified': False,
        'human_admission_changed': False, 'Gold_approved': False})


def main(config_path, once):
    cfg = read(config_path)
    assert sha(Path(__file__)) == cfg['controller_sha256']
    work = Path(cfg['work_directory'])
    work.mkdir(parents=True, exist_ok=True)
    lock = (work / 'assembly.lock').open('a+b')
    lock.seek(0); lock.write(b'0'); lock.flush(); lock.seek(0)
    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    status = {'pid': os.getpid(), 'started_at_UTC': utc(), 'running': True,
        'configuration_sha256': sha(config_path), 'scope': 'derived material assembly only; no solver dispatch or case admission',
        'jobs': {job['key']: {'state': 'pending'} for job in cfg['jobs']}}
    deadline = time.monotonic() + cfg['maximum_hours'] * 3600
    try:
        while time.monotonic() < deadline:
            for job in cfg['jobs']:
                item = status['jobs'][job['key']]
                try:
                    step(job, item, work)
                except Exception as error:
                    item.update(state='assembly_failed_requires_review', last_error=str(error), failed_at_UTC=utc())
                item['last_checked_at_UTC'] = utc()
            status['updated_at_UTC'] = utc()
            save(work / 'status.json', status)
            terminal = all(item['state'] in ['assembled_requires_visual_review', 'assembly_failed_requires_review',
                'terminal_incomplete_requires_review_no_assembly'] for item in status['jobs'].values())
            if once or terminal:
                break
            time.sleep(cfg['poll_seconds'])
    finally:
        status.update(running=False, exited_at_UTC=utc())
        save(work / 'status.json', status)
        lock.close()
    print(json.dumps(status, ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--once', action='store_true')
    args = parser.parse_args()
    main(args.config.resolve(), args.once)
