import math
import pytest
from evaluator.numerical_metrics import nmse,rmse,nrmse_percent,interpolate,positive_impulse,arrival_time


def test_known_nmse_fraction_and_percent():
    assert nmse([1,2],[2,4],minimum_energy=0)==1
    assert nrmse_percent([1,2],[2,4],scale=2)==pytest.approx(100*math.sqrt(2.5)/2)


@pytest.mark.parametrize('ref,pred',[([],[]),([1],[1,2]),([math.nan],[1]),([1],[math.inf])])
def test_rejects_nonfinite_and_mismatched_inputs(ref,pred):
    with pytest.raises(ValueError):rmse(ref,pred)


def test_nmse_near_zero_requires_absolute_fallback():
    with pytest.raises(ValueError,match='near_zero'):nmse([0,0],[0,0],minimum_energy=0)
    assert rmse([0,0],[1,1])==1


def test_arithmetic_overflow_is_explicit_error():
    with pytest.raises(ValueError,match='overflow'):nmse([1e308],[1e308],minimum_energy=0)
    with pytest.raises(ValueError,match='overflow'):rmse([-1e308],[1e308])


@pytest.mark.parametrize('time,grid',[([0,0,1],[0,1]),([1,0],[0,1]),([0,1],[-.1,1]),([0,1],[0,1.1])])
def test_no_duplicate_time_or_extrapolation(time,grid):
    with pytest.raises(ValueError):interpolate(time,[0]*len(time),grid)


def test_resampling_preserves_physical_time():
    assert interpolate([0,1],[0,2],[0,.25,.5,1])==[0,.5,1,2]


def test_positive_impulse_exact_zero_crossing_not_clipped_trapezoid():
    assert positive_impulse([0,1],[-1,1],0,1)==pytest.approx(.25)
    assert positive_impulse([0,.5,1],[0,2,0],0,1)==1
    with pytest.raises(ValueError):positive_impulse([0,.5],[0,2],0,1)


def test_arrival_detection_and_missing_wave_failure():
    assert arrival_time([0,1],[0,2],threshold=1,search_start=0,search_end=1)==.5
    with pytest.raises(ValueError,match='not_detected'):arrival_time([0,1],[0,.1],threshold=1,search_start=0,search_end=1)
