"""Observe and collect one already-created handle. No launch, retry or quota changes."""
import argparse, msvcrt, os, time
from pathlib import Path
from collect_local_docker_supplements import observe, collect, read, save, sha, utc


def main(config):
    cfg = read(config)
    assert sha(Path(__file__)) == cfg['observer_sha256']
    work = Path(cfg['work_directory'])
    job = cfg['job']
    record = read(work / 'cases' / job['key'] / 'physical_container.json')
    assert record['container_id'] == cfg['container_id']
    assert record['specification_sha256'] == cfg['specification_sha256']
    lock = (work / 'parallel_observer.lock').open('a+b')
    lock.seek(0); lock.write(b'0'); lock.flush(); lock.seek(0)
    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    status = dict(pid=os.getpid(), running=True, started_at_UTC=utc(),
                  configuration_sha256=sha(config), dispatch_or_retry_allowed=False)
    deadline = time.monotonic() + cfg['maximum_hours'] * 3600
    try:
        while time.monotonic() < deadline:
            try:
                observation, rec = observe(job, work)
                assert rec['container_id'] == cfg['container_id']
                save(Path(job['latest_observation']), observation)
                save(work / 'observations' / job['key'] / (str(time.time_ns())+'.json'), observation)
                status.update(last_observation=observation, last_error=None, last_success_at_UTC=utc())
                if observation['container_state']['Running']:
                    status['state'] = 'native_full_window_attempt_live'
                elif not (observation.get('run_receipt') or {}).get('finished_at'):
                    status['state'] = 'terminal_missing_receipt_needs_review'
                    break
                else:
                    report = collect(job, rec, work)
                    if report is False:
                        status['state'] = 'terminal_archive_helper_live'
                    else:
                        status.update(state='collected_verified_review_ready',
                            task_completion_pass=report['task_completion_pass'],
                            per_group_MAPE_percent=report['per_trial_MAPE_percent'],
                            pooled_MAPE_percent=report['pooled_MAPE_percent'],
                            model_match_approved=False, Gold_approved=False)
                        break
            except Exception as error:
                status.update(last_error=str(error), last_error_at_UTC=utc())
            finally:
                save(work / 'parallel_observer_status.json', status)
            time.sleep(cfg['poll_seconds'])
    finally:
        status.update(running=False, exited_at_UTC=utc())
        save(work / 'parallel_observer_status.json', status)
        lock.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', type=Path, required=True)
    main(parser.parse_args().config.resolve())
