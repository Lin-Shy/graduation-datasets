"""Resource-gated native validation and one physical attempt; no retries."""
import argparse, fcntl, hashlib, json, os, signal, subprocess, time
from pathlib import Path
from queue_validated_supplement import inspect


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(p, d):
    tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(d, indent=2)+'\n')
    tmp.replace(p)


def run(package, parents):
    assert os.name == 'posix' and os.getuid() == 1001
    assert parents and all(x.startswith('ch3-') and x.endswith('.service') for x in parents)
    for name in ['queue.json', 'run.json', 'run-case', 'native_validation']:
        assert not (package/name).exists(), 'Existing validation/queue/physical attempt refused: '+name
    spec = json.loads((package/'specification.json').read_text())
    for group, base in [('input_files', package/'case'), ('package_code', package), ('source_files', package)]:
        for r in spec[group]:
            assert digest(base/r['path']) == r['sha256'], r['path']
    receipt = {'case_id': package.name, 'pid': os.getpid(), 'uid': os.getuid(),
               'started_at': time.time(), 'maximum_wait_s': 604800,
               'state': 'waiting_for_resource_slot_before_native_validation',
               'specification_sha256': digest(package/'specification.json'),
               'queue_code_sha256': digest(Path(__file__)), 'parents': parents,
               'solver_restarts_permitted': False, 'physical_started_at': None}
    queue = package/'queue.json'
    save(queue, receipt)
    try:
        while time.time() < receipt['started_at']+receipt['maximum_wait_s']:
            lock = (package.parent/'continuation_dispatch.lock').open('a+b')
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                obs = inspect(package.parent, parents)
                receipt['last_slot_observation'] = obs
                save(queue, receipt)
                if obs['slot_ready']:
                    receipt.update(state='native_validation_started_once', native_validation_started_at=time.time())
                    save(queue, receipt)
                    # Holding the shared dispatcher lock through validation prevents a
                    # new continuation/new A04 task reserving the same native slot.
                    child = subprocess.Popen(['/bin/bash', str(package/'validate.sh')], cwd=package, start_new_session=True)
                    try:
                        code = child.wait(timeout=10800)
                    except subprocess.TimeoutExpired:
                        os.killpg(child.pid, signal.SIGTERM)
                        try:
                            child.wait(timeout=20)
                        except subprocess.TimeoutExpired:
                            os.killpg(child.pid, signal.SIGKILL)
                            child.wait()
                        receipt['state'] = 'native_validation_time_budget_exhausted_no_physical_dispatch'
                        return 4
                    receipt['validation_exit_code'] = code
                    validation = package/'native_validation/receipt.json'
                    if code or not validation.exists():
                        receipt['state'] = 'native_validation_failed_no_physical_dispatch'
                        return 4
                    v = json.loads(validation.read_text())
                    assert v['passed'] and not v['solver_started'] and v['finished_at']
                    assert v['specification_sha256'] == receipt['specification_sha256']
                    receipt['validation_receipt_sha256'] = digest(validation)
                    receipt.update(state='physical_runner_started_once', physical_started_at=time.time())
                    save(queue, receipt)
                    # The active queue unit remains a reservation visible to later
                    # tasks through their explicit parent DAG.
                    fcntl.flock(lock, fcntl.LOCK_UN)
                    code = subprocess.run(['/bin/bash', str(package/'start.sh')], cwd=package).returncode
                    receipt.update(state='physical_runner_returned', runner_exit_code=code)
                    return code
            except BlockingIOError:
                receipt['last_lock_busy_at'] = time.time()
                save(queue, receipt)
            finally:
                lock.close()
            time.sleep(60)
        receipt['state'] = 'wait_budget_exhausted_no_native_dispatch'
        return 3
    finally:
        receipt['queue_finished_at'] = time.time()
        save(queue, receipt)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--package', type=Path, required=True)
    p.add_argument('--parent-unit', action='append', required=True)
    a = p.parse_args()
    raise SystemExit(run(a.package.resolve(), a.parent_unit))
