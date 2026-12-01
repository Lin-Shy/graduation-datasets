from __future__ import annotations
import math
from .numerical_metrics import (interpolate, window, nrmse_percent, positive_impulse, arrival_time)
from .schemas import finite_number
from .experimental_reference import require_reference


def ape_percent(reference,prediction,*,resolution):
    if not all(finite_number(x) for x in (reference,prediction,resolution)) or resolution<0:
        raise ValueError("invalid_ape_input")
    if reference <= resolution:
        return {"status":"not_applicable","value":None,"reason":"reference_at_or_below_resolution"}
    return {"status":"ok","value":100*abs(prediction-reference)/abs(reference)}


def summarize_ape(rows):
    valid=[r["value"] for r in rows if r["status"]=="ok"]
    return {"name":"APE" if len(valid)==1 else "MAPE", "value":math.fsum(valid)/len(valid) if valid else None,
            "valid_sensors":len(valid),"total_sensors":len(rows),"unit":"percent"}


def compare_history(reference,prediction,contract,*,comparison_kind='agent_vs_gold',root=None):
    """Inputs are evaluator-extracted SI overpressure series, never agent assertions."""
    tier=require_reference(reference,comparison_kind=comparison_kind,root=root,contract=contract)
    if tier=='R2':raise ValueError('R2_table_does_not_supply_pressure_history')
    for key in ("condition_id","coordinate_system","pressure_definition","sensor_id","position_m","sampling_kind","normal"):
        if reference.get(key)!=prediction.get(key) or key not in reference:
            raise ValueError(f"incomparable:{key}")
    if reference.get("time_unit")!="s" or prediction.get("time_unit")!="s" or reference.get("pressure_unit")!="Pa" or prediction.get("pressure_unit")!="Pa":
        raise ValueError("incomparable_units")
    start,end=contract["window_s"]
    rt,rp=window(reference["time_s"],reference["overpressure_pa"],start,end)
    # trigger_offset_s is fixed from experiment metadata, never fitted.
    pt=[t+contract.get("trigger_offset_s",0.) for t in prediction["time_s"]]
    pp=interpolate(pt,prediction["overpressure_pa"],rt)
    _,native_prediction=window(pt,prediction["overpressure_pa"],start,end)
    result={"comparison_kind":comparison_kind,"data_tier":tier,
            "aligned":{"time_s":rt,"reference_pa":rp,"prediction_pa":pp}}
    if tier=='R3':result['digitization_uncertainty']=reference['digitization']['uncertainty']
    requested=contract.get("metrics",["peak","nrmse","arrival","impulse"])
    if "peak" in requested:
        result["peak_ape_percent"]=ape_percent(max(0.,max(rp)),max(0.,max(native_prediction)),resolution=contract["pressure_resolution_pa"])
    if "nrmse" in requested:
        result["nrmse_percent"]=nrmse_percent(rp,pp,scale=contract["nrmse_scale_pa"])
    if "impulse" in requested:
        a,b=contract["impulse_window_s"]
        ri=positive_impulse(reference["time_s"],reference["overpressure_pa"],a,b)
        pi=positive_impulse(pt,prediction["overpressure_pa"],a,b)
        result["impulse_ape_percent"]=ape_percent(ri,pi,resolution=contract["impulse_resolution_pa_s"])
    if "arrival" in requested:
        args={"threshold":contract["arrival_threshold_pa"],"search_start":start,"search_end":end}
        result["arrival_error_s"]=abs(arrival_time(reference["time_s"],reference["overpressure_pa"],**args)-arrival_time(pt,prediction["overpressure_pa"],**args))
    return result
