"""Same-snapshot phase closure; independent of individual phase bounds.

No alpha clipping or default acceptance epsilon is applied. A residual report
is evidence only; formal acceptance requires an explicit justified contract.
"""
import math
from .foam_fields import read_field
from .task_loader import safe_path


def phase_closure(directory, phases, cell_count, layout=None):
    if not isinstance(cell_count, int) or isinstance(cell_count, bool) or cell_count <= 0:
        raise ValueError('invalid_phase_cell_count')
    if not phases or len(set(phases)) != len(phases):
        raise ValueError('invalid_phase_list')
    arrays = []
    for phase in phases:
        field = read_field(safe_path(directory, 'alpha.'+phase), layout)
        if field['dimensions'] != [0]*7:
            raise ValueError('phase_closure_dimensions:'+phase)
        values = field['internal']
        if len(values) == 1:
            values = values*cell_count
        if len(values) != cell_count:
            raise ValueError('phase_closure_mesh_count:'+phase)
        if any(not math.isfinite(v) for v in values):
            raise ValueError('nonfinite_phase_fraction:'+phase)
        arrays.append(values)
    residuals = [math.fsum(parts)-1. for parts in zip(*arrays)]
    worst = max(range(cell_count), key=lambda i:abs(residuals[i]))
    return {'phases':list(phases), 'cell_count':cell_count,
            'maximum_absolute_residual':abs(residuals[worst]),
            'worst_cell_index':worst, 'worst_cell_values':{p:a[worst] for p,a in zip(phases,arrays)},
            'mean_absolute_residual':math.fsum(abs(r) for r in residuals)/cell_count,
            'individual_bounds_passed':all(0<=v<=1 for a in arrays for v in a),
            'acceptance_threshold':None, 'scientific_approval':False}


def validate_phase_closure(directory, rule, layout=None, *, actual_cell_count=None):
    maximum = rule.get('maximum_absolute_residual')
    if (not isinstance(maximum,(int,float)) or isinstance(maximum,bool) or
            not math.isfinite(maximum) or maximum < 0 or not rule.get('rationale')):
        return ['phase_closure_policy_not_justified']
    try:
        count=actual_cell_count if actual_cell_count is not None else rule['cell_count']
        if actual_cell_count is not None and rule.get('cell_count',actual_cell_count)!=actual_cell_count:
            return ['phase_closure_declared_mesh_count_mismatch']
        report = phase_closure(directory, rule['phases'], count, layout)
        return ['phase_closure_residual_exceeded'] if report['maximum_absolute_residual'] > maximum else []
    except (OSError, ValueError, KeyError, TypeError) as error:
        return ['phase_closure:'+str(error)]
