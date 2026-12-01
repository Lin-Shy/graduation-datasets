"""Reproducible pixel calibration. Never synthesizes a missing curve segment.

Image pixels have their origin at the top left. Each axis is calibrated from
its own explicit tick anchors; a negative y slope is expected, not hard coded.
The bounds and error estimates describe extraction, not CFD acceptance limits.
"""
from __future__ import annotations

import math
from pathlib import Path

from .numerical_metrics import interpolate, positive_impulse
from .schemas import finite_number
from .task_loader import safe_path, sha256

TIME_FACTORS = {'s': 1., 'ms': 1e-3, 'us': 1e-6, 'µs': 1e-6}
PRESSURE_FACTORS = {'Pa': 1., 'kPa': 1e3, 'MPa': 1e6, 'bar': 1e5, 'mbar': 100., 'psi': 6894.757293168}


def unit_factor(unit, quantity):
    table = TIME_FACTORS if quantity == 'time' else PRESSURE_FACTORS if quantity == 'pressure' else {}
    if unit not in table:
        raise ValueError('unsupported_unit:' + str(quantity) + ':' + str(unit))
    return table[unit]


def calibrate_axis(axis):
    scale = axis.get('scale')
    if scale not in ('linear', 'log10'):
        raise ValueError('unsupported_axis_scale')
    anchors = axis.get('anchors', [])
    if len(anchors) < 2:
        raise ValueError('at_least_two_axis_anchors_required')
    pixels, values = [], []
    for a in anchors:
        p, v = a['pixel'], a['value']
        if not finite_number(p) or not finite_number(v) or (scale == 'log10' and v <= 0):
            raise ValueError('invalid_calibration_anchor')
        pixels.append(p)
        values.append(math.log10(v) if scale == 'log10' else v)
    if len(set(pixels)) != len(pixels) or len(set(values)) < 2:
        raise ValueError('degenerate_or_duplicate_calibration_anchor')
    pm, vm = math.fsum(pixels)/len(pixels), math.fsum(values)/len(values)
    ss = math.fsum((p-pm)**2 for p in pixels)
    slope = math.fsum((p-pm)*(v-vm) for p, v in zip(pixels, values))/ss
    if slope == 0 or not math.isfinite(slope):
        raise ValueError('degenerate_axis_mapping')
    intercept = vm - slope*pm
    residuals = [(slope*p+intercept-v)/slope for p, v in zip(pixels, values)]
    maximum = max(abs(r) for r in residuals)
    limit = axis.get('max_residual_px')
    if not finite_number(limit) or limit < 0:
        raise ValueError('explicit_calibration_residual_limit_required')
    if maximum > limit:
        raise ValueError('calibration_residual_exceeds_limit')
    return {'scale': scale, 'unit': axis['unit'], 'slope': slope, 'intercept': intercept,
            'pixel_range': [min(pixels), max(pixels)], 'anchors': anchors,
            'maximum_residual_px': maximum,
            'residual_check': 'overdetermined' if len(anchors) >= 3 else 'two_point_no_independent_residual_check'}


def axis_value(model, pixel):
    if not finite_number(pixel):
        raise ValueError('nonfinite_pixel')
    v = model['slope']*pixel + model['intercept']
    try:
        value = 10.**v if model['scale'] == 'log10' else v
    except OverflowError:
        raise ValueError('axis_mapping_overflow') from None
    if not math.isfinite(value):
        raise ValueError('axis_mapping_overflow')
    return value


def map_pixels(calibration, points, expected_sensor_id, expected_curve_id):
    x, y = calibrate_axis(calibration['x_axis']), calibrate_axis(calibration['y_axis'])
    tf = unit_factor(x['unit'], 'time')
    pf = unit_factor(y['unit'], 'pressure')
    bounds = calibration.get('plot_bounds_px')
    if not bounds or len(bounds) != 4 or not all(finite_number(z) for z in bounds):
        raise ValueError('explicit_plot_bounds_required')
    left, top, right, bottom = bounds
    if right <= left or bottom <= top:
        raise ValueError('invalid_plot_bounds')
    if not points:
        raise ValueError('empty_picked_curve')
    rows = []
    for p in points:
        if p.get('sensor_id') != expected_sensor_id or p.get('curve_id') != expected_curve_id:
            raise ValueError('mixed_curve_or_sensor_identity')
        if p.get('curve_kind') != 'experimental':
            raise ValueError('curve_not_identified_as_experimental')
        px, py = p['x_px'], p['y_px']
        if not finite_number(px) or not finite_number(py) or not (left <= px <= right and top <= py <= bottom):
            raise ValueError('point_outside_plot_bounds')
        if p.get('status', 'visible') != 'visible':
            raise ValueError('invisible_or_ambiguous_point_cannot_be_numeric')
        for mask in calibration.get('excluded_regions', []):
            l, t, r, b = mask['bounds_px']
            if l <= px <= r and t <= py <= b:
                raise ValueError('point_in_excluded_region:' + mask['reason'])
        rows.append({'time_s': axis_value(x, px)*tf, 'pressure_pa': axis_value(y, py)*pf,
                     'x_px': px, 'y_px': py, 'sensor_id': expected_sensor_id,
                     'curve_id': expected_curve_id, 'segment_id': str(p.get('segment_id', '0'))})
    rows.sort(key=lambda r: r['time_s'])
    if any(b['time_s'] <= a['time_s'] for a, b in zip(rows, rows[1:])):
        raise ValueError('duplicate_time_samples_require_explicit_centerline_selection')
    return rows, {'x_axis': x, 'y_axis': y}


def extraction_uncertainty(models, rows, *, line_width_px, localization_px):
    """Conservative pixel envelope, not a statistical confidence interval."""
    if not all(finite_number(x) and x >= 0 for x in (line_width_px, localization_px)):
        raise ValueError('invalid_pixel_uncertainty')
    result = {}
    for name, coordinate, quantity in [('x_axis', 'x_px', 'time'), ('y_axis', 'y_px', 'pressure')]:
        m = models[name]
        radius = line_width_px/2 + localization_px + m['maximum_residual_px']
        factor = unit_factor(m['unit'], quantity)
        errors = [max(abs(axis_value(m, r[coordinate]+d)-axis_value(m, r[coordinate])) for d in (-radius, radius))*factor for r in rows]
        result[quantity+'_abs_'+('s' if quantity == 'time' else 'pa')] = max(errors)
    result['method'] = 'line_half_width_plus_localization_plus_anchor_residual_envelope'
    result['statistical_confidence_interval'] = False
    return result


def compare_repeat_traces(first, second):
    """Only a recorded independent acquisition can establish repeat tracing."""
    if len(first) < 2 or len(second) < 2:
        raise ValueError('insufficient_repeat_points')
    if any(len({r['segment_id'] for r in seq}) != 1 for seq in (first, second)):
        raise ValueError('repeat_comparison_cannot_bridge_gaps')
    start = max(first[0]['time_s'], second[0]['time_s'])
    end = min(first[-1]['time_s'], second[-1]['time_s'])
    grid = sorted(set([start, end]+[r['time_s'] for r in first+second if start < r['time_s'] < end]))
    if end <= start:
        raise ValueError('no_repeat_overlap')
    values = [interpolate([r['time_s'] for r in seq], [r['pressure_pa'] for r in seq], grid) for seq in (first, second)]
    peaks = [max(seq, key=lambda r: r['pressure_pa']) for seq in (first, second)]
    return {'peak_difference_pa': abs(peaks[0]['pressure_pa']-peaks[1]['pressure_pa']),
            'peak_time_difference_s': abs(peaks[0]['time_s']-peaks[1]['time_s']),
            'common_window_s': [start, end],
            'maximum_common_grid_difference_pa': max(abs(a-b) for a, b in zip(*values))}


def table_crosscheck(rows, published_peak_pa, absolute_tolerance_pa):
    if not finite_number(published_peak_pa) or not finite_number(absolute_tolerance_pa) or absolute_tolerance_pa < 0:
        raise ValueError('invalid_table_crosscheck')
    peak = max(r['pressure_pa'] for r in rows)
    difference = abs(peak-published_peak_pa)
    return {'published_peak_pa': published_peak_pa, 'digitized_peak_pa': peak,
            'difference_pa': difference, 'tolerance_pa': absolute_tolerance_pa,
            'within_tolerance': difference <= absolute_tolerance_pa,
            'scope': 'extraction_crosscheck_not_gold_acceptance'}


def curve_summary(rows, *, impulse_window_s=None, pressure_definition=None):
    peak = max(rows, key=lambda r: r['pressure_pa'])
    result = {'observed_peak_pa': peak['pressure_pa'], 'observed_peak_time_s': peak['time_s'],
              'peak_is_visible_sample_not_inferred': True, 'positive_impulse_pa_s': None}
    if impulse_window_s is not None:
        if pressure_definition != 'gauge_static':
            raise ValueError('impulse_requires_confirmed_overpressure_definition')
        if len({r['segment_id'] for r in rows}) != 1:
            raise ValueError('impulse_cannot_bridge_unobserved_gaps')
        result['positive_impulse_pa_s'] = positive_impulse([r['time_s'] for r in rows], [r['pressure_pa'] for r in rows], *impulse_window_s)
        result['impulse_window_s'] = impulse_window_s
        result['impulse_definition'] = 'observed_window_positive_area_not_automatically_full_positive_phase'
    return result


def verify_provenance(root, records):
    if not records:
        raise ValueError('empty_digitization_provenance')
    for record in records:
        path = safe_path(Path(root), record['path'])
        if not path.is_file() or sha256(path) != record['sha256']:
            raise ValueError('digitization_hash_mismatch:' + record['path'])
    return True


def classify_quality(*, models, uncertainty, policy, repeated=False, ambiguous=False):
    """Quality classes require explicit predeclared extraction limits.

    Limits concern digitization and must never be inferred from CFD errors.
    An absent policy or repeat remains low confidence, without inventing data.
    """
    if ambiguous:
        return 'not_extractable'
    if not policy or not policy.get('evidence'):
        return 'low_confidence'
    for key in ('maximum_pressure_abs_pa', 'maximum_time_abs_s'):
        if not finite_number(policy.get(key)) or policy[key] < 0:
            raise ValueError('invalid_quality_policy')
    if uncertainty['pressure_abs_pa'] > policy['maximum_pressure_abs_pa'] or uncertainty['time_abs_s'] > policy['maximum_time_abs_s']:
        return 'low_confidence'
    overdetermined = all(m['residual_check'] == 'overdetermined' for m in models.values())
    if repeated and overdetermined:
        return 'high_confidence'
    return 'moderate_confidence' if repeated else 'low_confidence'
