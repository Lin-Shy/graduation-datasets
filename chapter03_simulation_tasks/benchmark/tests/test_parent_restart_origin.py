from evaluator.task_loader import dump,sha256
from tools.update_construction_progress import identity
from tools.update_parent_evidence import restart_matches_original


def test_operator_restart_cannot_substitute_another_origin_or_shorter_target(tmp_path):
    old=tmp_path/'original-build.json';run=tmp_path/'original-run.json'
    new=tmp_path/'restart-build.json';resumed=tmp_path/'restart-run.json'
    original={'input_files':[{'path':'system/controlDict','sha256':'fixed-original'}],'end_time_s':.005}
    dump(old,original);dump(run,{'solver_completed':False,'last_log_time_s':.0017})
    record={'input_files':[{'path':'system/controlDict','sha256':'latestTime'}],'end_time_s':.005,
        'restart':{'original_physical_input_identity_sha256':identity(original),'original_build_sha256':sha256(old),
            'original_run_receipt_sha256':sha256(run)}}
    dump(new,record);dump(resumed,{'build_sha256':sha256(new)})
    assert restart_matches_original(old,run,new,resumed)
    dump(run,{'solver_completed':True,'last_log_time_s':.005})
    assert not restart_matches_original(old,run,new,resumed)
    dump(run,{'solver_completed':False,'last_log_time_s':.0017})
    record['end_time_s']=.001;dump(new,record);dump(resumed,{'build_sha256':sha256(new)})
    assert not restart_matches_original(old,run,new,resumed)
    record['end_time_s']=.005;record['restart']['original_build_sha256']='another-case'
    dump(new,record);dump(resumed,{'build_sha256':sha256(new)})
    assert not restart_matches_original(old,run,new,resumed)
