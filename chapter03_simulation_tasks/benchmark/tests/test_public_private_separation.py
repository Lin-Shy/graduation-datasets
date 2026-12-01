from evaluator.staging import detect_private_inputs
from evaluator.task_loader import sha256,ROOT,load


def test_explicit_public_initial_configuration_may_share_solver_template(tmp_path):
    root=tmp_path/'benchmark';private=root/'references/construction/example/system';private.mkdir(parents=True)
    config=private/'controlDict';config.write_text('endTime .003;')
    public=tmp_path/'staged';public.mkdir();(public/'controlDict').write_bytes(config.read_bytes())
    assert detect_private_inputs(public,root)==['controlDict']
    assert not detect_private_inputs(public,root,[sha256(config)])


def test_listing_private_pressure_hash_cannot_authorise_test_gold(tmp_path):
    root=tmp_path/'benchmark';private=root/'references/runs/example';private.mkdir(parents=True)
    result=private/'A01-pressure.csv';result.write_text('time_s,pressure_pa\n0,123\n')
    public=tmp_path/'staged';public.mkdir();(public/'pretend-public.csv').write_bytes(result.read_bytes())
    assert detect_private_inputs(public,root,[sha256(result)])==['pretend-public.csv']


def test_all_existing_basic_parents_use_actual_separate_initial_inputs():
    for i in range(1,11):
        parent=load(ROOT/f'parent_cases/B{i:02}/reference.yaml')
        assert parent['snapshot'].startswith('public/parent_cases/')
        assert parent['public_initial_files_verified']
        for row in parent['files']:
            assert row['path'].startswith(parent['snapshot']+'/')
            assert sha256(ROOT/row['path'])==row['sha256']
