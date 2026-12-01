"""Analytic controls for digitization, separate from scientific approval."""
import copy
import csv
import json
from pathlib import Path
import subprocess
import sys

import pytest

from evaluator.digitization import (calibrate_axis, axis_value, map_pixels, unit_factor,
    extraction_uncertainty, compare_repeat_traces, table_crosscheck, curve_summary,
    verify_provenance, classify_quality)
from evaluator.task_loader import sha256


def fixture():
    calibration = {
        'x_axis': {'scale': 'linear', 'unit': 'ms', 'max_residual_px': .01,
                   'anchors': [{'pixel': 10, 'value': 2}, {'pixel': 60, 'value': 3}, {'pixel': 110, 'value': 4}]},
        'y_axis': {'scale': 'linear', 'unit': 'kPa', 'max_residual_px': .01,
                   'anchors': [{'pixel': 100, 'value': -10}, {'pixel': 50, 'value': 40}, {'pixel': 0, 'value': 90}]},
        'plot_bounds_px': [10, 0, 110, 100]}
    points = [{'x_px': x, 'y_px': y, 'sensor_id': 'P1', 'curve_id': 'experiment_run4',
               'curve_kind': 'experimental', 'segment_id': '0', 'status': 'visible'}
              for x, y in [(10, 90), (60, 0), (110, 90)]]
    return calibration, points


def test_nonzero_origin_and_inverted_y_map_to_si():
    c, p = fixture()
    rows, models = map_pixels(c, p, 'P1', 'experiment_run4')
    assert [r['time_s'] for r in rows] == pytest.approx([.002, .003, .004])
    assert [r['pressure_pa'] for r in rows] == pytest.approx([0, 90000, 0])
    assert models['y_axis']['slope'] < 0


def test_logarithmic_ticks_are_not_linear_interpolation():
    a = {'scale': 'log10', 'unit': 'Pa', 'max_residual_px': .01,
         'anchors': [{'pixel': 0, 'value': 1}, {'pixel': 100, 'value': 100}]}
    model = calibrate_axis(a)
    assert axis_value(model, 50) == pytest.approx(10)
    a['anchors'][0]['value'] = 0
    with pytest.raises(ValueError, match='invalid_calibration_anchor'):
        calibrate_axis(a)


def test_third_tick_detects_bad_calibration():
    c, _ = fixture()
    c['x_axis']['anchors'][1]['value'] = 3.2
    with pytest.raises(ValueError, match='calibration_residual'):
        calibrate_axis(c['x_axis'])


@pytest.mark.parametrize('anchors', [[], [{'pixel': 1, 'value': 2}],
    [{'pixel': 1, 'value': 2}, {'pixel': 1, 'value': 3}],
    [{'pixel': 1, 'value': 2}, {'pixel': 3, 'value': 2}]])
def test_missing_and_degenerate_anchors_rejected(anchors):
    c, _ = fixture()
    c['x_axis']['anchors'] = anchors
    with pytest.raises(ValueError):
        calibrate_axis(c['x_axis'])


@pytest.mark.parametrize('field,value', [('sensor_id', 'P2'), ('curve_id', 'simulation'),
    ('curve_kind', 'numerical'), ('status', 'occluded'), ('x_px', 999)])
def test_curve_confusion_invisible_and_outside_points_rejected(field, value):
    c, p = fixture()
    p[1][field] = value
    with pytest.raises(ValueError):
        map_pixels(c, p, 'P1', 'experiment_run4')


def test_hidden_peak_never_interpolated_and_no_impulse_over_gap():
    c, p = fixture()
    c['excluded_regions'] = [{'bounds_px': [55, 0, 65, 10], 'reason': 'legend covers experimental peak'}]
    with pytest.raises(ValueError, match='excluded_region'):
        map_pixels(c, p, 'P1', 'experiment_run4')
    p.pop(1)
    p[1]['segment_id'] = '1'
    rows, _ = map_pixels(c, p, 'P1', 'experiment_run4')
    with pytest.raises(ValueError, match='gaps'):
        curve_summary(rows, impulse_window_s=[.002, .004], pressure_definition='gauge_static')


def test_units_uncertainty_and_table_crosscheck():
    assert unit_factor('us', 'time') == 1e-6
    assert unit_factor('bar', 'pressure') == 100000
    with pytest.raises(ValueError, match='unsupported_unit'):
        unit_factor('kPa', 'time')
    c, p = fixture()
    rows, models = map_pixels(c, p, 'P1', 'experiment_run4')
    u = extraction_uncertainty(models, rows, line_width_px=2, localization_px=.5)
    assert u['time_abs_s'] == pytest.approx(.00003)
    assert u['pressure_abs_pa'] == pytest.approx(1500)
    assert not u['statistical_confidence_interval']
    assert table_crosscheck(rows, 90000, 100)['within_tolerance']
    assert not table_crosscheck(rows, 95000, 100)['within_tolerance']


def test_repeat_trace_metrics_are_from_actual_supplied_picks():
    c, p = fixture()
    first, _ = map_pixels(c, p, 'P1', 'experiment_run4')
    p[1]['y_px'] = 2
    p[1]['x_px'] = 61
    second, _ = map_pixels(c, p, 'P1', 'experiment_run4')
    comparison = compare_repeat_traces(first, second)
    assert comparison['peak_difference_pa'] == pytest.approx(2000)
    assert comparison['peak_time_difference_s'] == pytest.approx(.00002)


def test_positive_impulse_requires_pressure_definition():
    c, p = fixture()
    rows, _ = map_pixels(c, p, 'P1', 'experiment_run4')
    with pytest.raises(ValueError, match='confirmed_overpressure'):
        curve_summary(rows, impulse_window_s=[.002, .004])
    result = curve_summary(rows, impulse_window_s=[.002, .004], pressure_definition='gauge_static')
    assert result['positive_impulse_pa_s'] == pytest.approx(90)


def test_quality_does_not_promote_unrepeated_or_missing_policy():
    c, p = fixture()
    rows, models = map_pixels(c, p, 'P1', 'experiment_run4')
    u = extraction_uncertainty(models, rows, line_width_px=2, localization_px=.5)
    assert classify_quality(models=models, uncertainty=u, policy=None) == 'low_confidence'
    policy = {'evidence': ['predeclared_limits.json'], 'maximum_pressure_abs_pa': 2000, 'maximum_time_abs_s': .0001}
    assert classify_quality(models=models, uncertainty=u, policy=policy) == 'low_confidence'
    assert classify_quality(models=models, uncertainty=u, policy=policy, repeated=True) == 'high_confidence'
    policy['maximum_pressure_abs_pa'] = 100
    assert classify_quality(models=models, uncertainty=u, policy=policy, repeated=True) == 'low_confidence'


def test_hash_changes_and_path_escape_rejected(tmp_path):
    p = tmp_path/'curve.csv'
    p.write_text('time,pressure\n0,0\n', encoding='utf8')
    records = [{'path': p.name, 'sha256': sha256(p)}]
    assert verify_provenance(tmp_path, records)
    p.write_text('time,pressure\n0,1\n', encoding='utf8')
    with pytest.raises(ValueError, match='hash_mismatch'):
        verify_provenance(tmp_path, records)
    with pytest.raises(ValueError):
        verify_provenance(tmp_path, [{'path': '../outside.csv', 'sha256': '0'*64}])


def test_cli_emits_real_overlay_and_retains_review_pending(tmp_path):
    from PIL import Image
    c, points = fixture()
    source = tmp_path/'figure.png'
    # Synthetic analytic fixture is a software control, never an experimental asset.
    Image.new('RGB', (120, 110), 'white').save(source)
    c['source_image_sha256'] = sha256(source)
    cal = tmp_path/'input_cal.json'
    cal.write_text(json.dumps(c), encoding='utf8')
    picks = tmp_path/'picks.csv'
    with picks.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=points[0].keys())
        w.writeheader()
        w.writerows(points)
    meta = tmp_path/'metadata.json'
    meta.write_text(json.dumps({'sensor_id': 'P1', 'curve_id': 'experiment_run4', 'line_width_px': 1,
        'localization_px': .5, 'source_figure': 'synthetic_software_control_only',
        'extraction_method': 'analytic_control'}), encoding='utf8')
    tool = Path(__file__).resolve().parents[1]/'tools/digitize_experiment.py'
    output = tmp_path/'export'
    run = subprocess.run([sys.executable, str(tool), 'extract', '--image', str(source), '--calibration', str(cal),
        '--points', str(picks), '--metadata', str(meta), '--output', str(output)], capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    assert (output/'digitization_overlay.png').stat().st_size > 0
    assert (output/'digitized_curve_review.png').stat().st_size > 0
    q = json.loads((output/'digitization_quality.json').read_text())
    assert not q['formal_scoring_eligible'] and q['human_review']['status'] == 'pending'
    provenance = json.loads((output/'extraction_provenance.json').read_text())
    assert provenance['data_tier'] == 'R3' and not provenance['raw_instrument_record']
    assert verify_provenance(output, provenance['files'])
