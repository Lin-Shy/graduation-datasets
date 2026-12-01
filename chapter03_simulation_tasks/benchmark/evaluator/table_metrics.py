"""Compare only quantities actually available in a published numerical table."""
from .experimental_metrics import ape_percent
from .numerical_metrics import arrival_time,positive_impulse,window
from .schemas import finite_number
from .experimental_reference import require_reference

UNITS={'peak_overpressure':'Pa','arrival_time':'s','positive_impulse':'Pa s'}


def compare_observations(reference,prediction,contract,*,comparison_kind='gold_vs_experiment',root=None):
    if reference is None or not reference.get('observations'):
        return {'status':'not_evaluable','reason':'missing_experimental_observations','metrics':{},'comparison_kind':comparison_kind}
    tier=require_reference(reference,comparison_kind=comparison_kind,root=root,default_tier='R2',contract=contract)
    if tier=='R0':raise ValueError('published_observations_require_experimental_reference')
    for key in ('condition_id','sensor_id','position_m','sampling_kind','normal','coordinate_system','pressure_definition'):
        if key not in reference or reference[key]!=prediction.get(key):raise ValueError('incomparable:'+key)
    if prediction.get('time_unit')!='s' or prediction.get('pressure_unit')!='Pa':raise ValueError('incomparable_units')
    times=[x+contract.get('trigger_offset_s',0.) for x in prediction['time_s']]
    values=prediction['overpressure_pa'];result={}
    quantities=[row.get('quantity') for row in reference['observations']]
    if len(quantities)!=len(set(quantities)):raise ValueError('duplicate_table_quantity_for_sensor')
    for row in reference['observations']:
        quantity=row['quantity'];name=quantity+'_error'
        if row.get('unit')!=UNITS.get(quantity):raise ValueError('table_units_or_quantity_mismatch')
        if not finite_number(row.get('value')):
            result[name]={'status':'not_evaluable','value':None,'reason':'missing_published_value'};continue
        try:
            if quantity=='peak_overpressure':
                start,end=contract['window_s'];_,v=window(times,values,start,end)
                metric=ape_percent(row['value'],max(0.,max(v)),resolution=contract['pressure_resolution_pa'])
                metric['unit']='percent'
            elif quantity=='positive_impulse':
                if row.get('definition')!='integral_max_overpressure_zero_over_window':raise ValueError('unmatched_impulse_definition')
                start,end=contract['impulse_window_s']
                if row.get('window_s')!=[start,end]:raise ValueError('unmatched_impulse_window')
                metric=ape_percent(row['value'],positive_impulse(times,values,start,end),resolution=contract['impulse_resolution_pa_s'])
                metric['unit']='percent'
            elif quantity=='arrival_time':
                if row.get('definition')!='threshold_crossing' or row.get('threshold_pa')!=contract['arrival_threshold_pa']:
                    raise ValueError('unmatched_arrival_definition')
                start,end=contract['window_s']
                predicted=arrival_time(times,values,threshold=contract['arrival_threshold_pa'],search_start=start,search_end=end)
                metric={'status':'ok','value':abs(predicted-row['value']),'unit':'s'}
            else:raise ValueError('unsupported_table_quantity')
        except (KeyError,ValueError) as e:
            metric={'status':'not_evaluable','value':None,'reason':str(e)}
        result[name]=metric
    valid=sum(x['status']=='ok' for x in result.values())
    return {'status':'ok' if valid==len(result) else 'partial' if valid else 'not_evaluable',
            'comparison_kind':comparison_kind,'data_tier':tier,
            **({'digitization_uncertainty':reference['digitization']['uncertainty']} if tier=='R3' else {}),
            'metrics':result,'available_quantities':valid,'requested_quantities':len(result),
            'history_nrmse':{'status':'not_evaluable','reason':'table_does_not_supply_pressure_history'}}
