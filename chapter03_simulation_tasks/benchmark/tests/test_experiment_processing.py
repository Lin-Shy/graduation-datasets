import importlib.util
from pathlib import Path
from evaluator.task_loader import ROOT,load,sha256


def test_actual_public_raw_hashes_and_lossless_units(tmp_path):
    directory=ROOT/'references/experiments/mendeley-zv7y78twd9-v2'
    for record in load(directory/'download_manifest.json'):
        assert sha256(ROOT/record['path'])==record['publisher_sha256']
    spec=importlib.util.spec_from_file_location('prepare_experiment',ROOT/'tools/prepare_experiment.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    result=module.convert(directory/'raw/C4_20g001.txt',tmp_path/'converted.csv')
    assert result['samples_per_sensor']==20001 and result['end_s']==.04
    lines=(tmp_path/'converted.csv').read_text().splitlines()
    assert lines[0]=='time_s,sensor_id,pressure_recorded_pa'
    assert lines[1]=='0,Pi02,605410'
    assert result['comparison_admitted'] is False
