"""No epsilon substitution, extrapolation, best shift, or DTW."""
from __future__ import annotations
import bisect
import math
from .schemas import finite_number


def vector(values):
    values = list(values)
    if not values or not all(finite_number(x) for x in values):
        raise ValueError("empty_or_nonfinite_series")
    return values


def paired(reference, prediction):
    a,b = vector(reference),vector(prediction)
    if len(a) != len(b):
        raise ValueError("length_mismatch")
    return a,b


def rmse(reference, prediction):
    a,b = paired(reference,prediction)
    differences=[y-x for x,y in zip(a,b)]
    if not all(math.isfinite(d) for d in differences):raise ValueError('numeric_difference_overflow')
    result=math.hypot(*differences)/math.sqrt(len(a))
    if not math.isfinite(result):raise ValueError('rmse_overflow')
    return result


def nmse(reference, prediction, *, minimum_energy):
    a,b = paired(reference,prediction)
    try:energy = math.fsum(x*x for x in a)
    except OverflowError:raise ValueError('reference_energy_overflow') from None
    if not math.isfinite(energy):raise ValueError('reference_energy_overflow')
    if not finite_number(minimum_energy) or minimum_energy < 0:
        raise ValueError("invalid_minimum_energy")
    if energy <= minimum_energy:
        raise ValueError("near_zero_reference_energy:use_frozen_absolute_fallback")
    try:result=math.fsum((y-x)**2 for x,y in zip(a,b))/energy
    except OverflowError:raise ValueError('nmse_overflow') from None
    if not math.isfinite(result):raise ValueError('nmse_overflow')
    return result


def nrmse_percent(reference, prediction, *, scale):
    if not finite_number(scale) or scale <= 0:
        raise ValueError("invalid_reference_scale")
    return 100 * rmse(reference,prediction)/scale


def time_axis(times):
    times = vector(times)
    if len(times) < 2 or any(b <= a for a,b in zip(times,times[1:])):
        raise ValueError("time_not_strictly_increasing")
    return times


def interpolate(times, values, grid):
    times = time_axis(times)
    values = vector(values)
    grid = time_axis(grid)
    if len(times) != len(values):
        raise ValueError("time_value_length_mismatch")
    if grid[0] < times[0] or grid[-1] > times[-1]:
        raise ValueError("incomplete_window_no_extrapolation")
    output=[]
    for t in grid:
        i = min(max(bisect.bisect_right(times,t)-1,0),len(times)-2)
        f=(t-times[i])/(times[i+1]-times[i])
        output.append(values[i]*(1-f)+values[i+1]*f)
    return output


def window(times,values,start,end):
    times = time_axis(times)
    if not finite_number(start) or not finite_number(end) or end <= start:
        raise ValueError("invalid_window")
    grid=[start]+[t for t in times if start<t<end]+[end]
    return grid,interpolate(times,values,grid)


def positive_impulse(times,values,start,end):
    t,p=window(times,values,start,end)
    area=0.
    for t0,t1,p0,p1 in zip(t,t[1:],p,p[1:]):
        dt=t1-t0
        if p0>=0 and p1>=0:
            area+=dt*(p0+p1)/2
        elif p0>0:
            area+=dt*p0*p0/(2*(p0-p1))
        elif p1>0:
            area+=dt*p1*p1/(2*(p1-p0))
    return area


def arrival_time(times,values,*,threshold,search_start,search_end):
    if not finite_number(threshold) or threshold<=0:
        raise ValueError("invalid_arrival_threshold")
    t,p=window(times,values,search_start,search_end)
    # Signal already above threshold at start has unobserved arrival.
    if p[0]>=threshold:
        raise ValueError("arrival_before_window")
    for t0,t1,p0,p1 in zip(t,t[1:],p,p[1:]):
        if p0<threshold<=p1:
            return t0+(t1-t0)*(threshold-p0)/(p1-p0)
    raise ValueError("arrival_not_detected")
