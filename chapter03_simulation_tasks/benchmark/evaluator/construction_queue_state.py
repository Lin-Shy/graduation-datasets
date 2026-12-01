"""Separate a bounded collector's stopping condition from queue completion."""
def construction_queue_status(*,native_process_count,pending_jobs,active_jobs,stop_reason):
    if native_process_count<0 or pending_jobs<0 or active_jobs<0:raise ValueError('negative_queue_count')
    idle=native_process_count==0 and active_jobs==0
    complete=idle and pending_jobs==0
    budget_ended=idle and stop_reason=='queue_wall_budget_exhausted'
    return {'whole_queue_completed':complete,'collector_may_exit':complete or budget_ended,
        'queue_budget_ended_with_pending_jobs':budget_ended and pending_jobs>0,
        'scope':'Queue dispatch/termination state only; not solver completeness, Gold generation, or scientific approval.'}
