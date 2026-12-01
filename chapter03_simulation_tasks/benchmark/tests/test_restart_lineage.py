import copy
from evaluator.restart_lineage import verify_operator_restart,input_identity
from evaluator.task_loader import dump,sha256


def restart_fixture(root):
    old=root/'old'/'B07-1';new=root/'new'/'B07-1'
    files={'system/controlDict':'startFrom startTime;\nendTime .005;\n',
           'constant/phaseProperties':'fixed EOS', '0/alpha.c4':'initial',
           '0.003/p':'checkpoint','postProcessing/probes/0/p':'# Probe 0 (0 0 0)\n0 100000\n0.003 200000\n'}
    for base in (old,new):
        for rel,text in files.items():
            path=base/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)
    initial={'source':{'radius':.0255},'probes_m':[[0,0,0]],'end_time_s':.005,'baseline_pa':100000.,
             'input_files':[{'path':p,'sha256':sha256(old/p)} for p in files if p.startswith(('system/','constant/','0/'))]}
    dump(old.parent/'B07-1-build.json',initial)
    run={'completed_utc':'2026-10-22T00:00:00Z','solver_completed':False,
         'output_files':[{'path':p,'sha256':sha256(old/p)} for p in files]}
    dump(old.parent/'B07-1-run.json',run)
    resumed=copy.deepcopy(initial)
    resumed['restart']={'original_run_receipt_sha256':sha256(old.parent/'B07-1-run.json'),
        'original_build_sha256':sha256(old.parent/'B07-1-build.json'),
        'original_physical_input_identity_sha256':input_identity(initial),
        'checkpoint_directory':'0.003','checkpoint_time_s':.003,'previous_probe_path':'restart_history/previous-probes-p'}
    (new/'system/controlDict').write_text(files['system/controlDict'].replace('startTime','latestTime'))
    (new/'restart_history').mkdir();(new/'restart_history/previous-probes-p').write_text(files['postProcessing/probes/0/p'])
    dump(new.parent/'B07-1-build.json',resumed);dump(new.parent/'B07-1-restart-origin.json',run)
    return old,new,initial


def test_restart_rejects_checkpoint_or_physics_changes(tmp_path):
    old,new,original=restart_fixture(tmp_path)
    assert verify_operator_restart(new,original,old)==[]
    (new/'0.003/p').write_text('tampered checkpoint')
    assert 'restart_checkpoint_or_initial_hash:0.003/p' in verify_operator_restart(new,original,old)
    (new/'system/controlDict').write_text('startFrom latestTime;\nendTime .004;\n')
    assert 'restart_control_change_not_start_mode_only' in verify_operator_restart(new,original,old)


def test_restart_rejects_changed_source_receipt(tmp_path):
    old,new,original=restart_fixture(tmp_path)
    receipt=old.parent/'B07-1-run.json';receipt.write_text(receipt.read_text()+'\n')
    assert 'restart_predecessor_receipt_hash' in verify_operator_restart(new,original,old)


def test_restart_rejects_new_model_dictionary(tmp_path):
    old,new,original=restart_fixture(tmp_path)
    (new/'constant/fvModels').write_text('unapproved alpha source term')
    assert 'restart_added_or_changed_runtime_input:constant/fvModels' in verify_operator_restart(new,original,old)


def test_nested_restart_authenticates_both_ancestors_and_native_join(tmp_path):
    from tools.native_restart_prefix import join_native_prefix
    import shutil
    old,first,original=restart_fixture(tmp_path)
    first_build=load_for_test=__import__('json').loads((first.parent/'B07-1-build.json').read_text())
    first_build['restart'].update(original_case='/operator/continuation-old/B07-1',
        resumed_probe_path='postProcessing/probes/0.003/p')
    dump(first.parent/'B07-1-build.json',first_build)
    for path,text in [('0.004/p','second checkpoint'),('postProcessing/probes/0.003/p','# Probe 0 (0 0 0)\n0.003 200000\n0.004 150000\n')]:
        p=first/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
    run={'completed_utc':'2026-10-25T00:00:00Z','solver_completed':False,
        'output_files':[{'path':p.relative_to(first).as_posix(),'sha256':sha256(p)} for p in first.rglob('*') if p.is_file()]}
    dump(first.parent/'B07-1-run.json',run)
    second=tmp_path/'second/B07-1';shutil.copytree(first,second)
    b=copy.deepcopy(first_build);prior=b['restart']
    parts=[{'path':prior['previous_probe_path'],'lower_exclusive_s':None,'upper_inclusive_s':.003},
        {'path':prior['resumed_probe_path'],'lower_exclusive_s':.003,'upper_inclusive_s':.004}]
    text=join_native_prefix([((first/r['path']).read_text(),r['lower_exclusive_s'],r['upper_inclusive_s']) for r in parts])
    (second/'restart_history/previous-probes-p').write_text(text)
    b['restart']={**prior,'checkpoint_time_s':.004,'checkpoint_directory':'0.004',
        'original_case':'/operator/continuation-new/B07-1',
        'original_run_receipt_sha256':sha256(first.parent/'B07-1-run.json'),
        'original_build_sha256':sha256(first.parent/'B07-1-build.json'),
        'prefix_sources':[{**r,'sha256':sha256(first/r['path'])} for r in parts],'predecessor_restart':prior}
    dump(second.parent/'B07-1-build.json',b);dump(second.parent/'B07-1-restart-origin.json',run)
    assert verify_operator_restart(second,original,first)==[]
    (second/'restart_history/previous-probes-p').write_text(text.replace('150000','150001'))
    assert 'restart_joined_prefix_changed' in verify_operator_restart(second,original,first)
