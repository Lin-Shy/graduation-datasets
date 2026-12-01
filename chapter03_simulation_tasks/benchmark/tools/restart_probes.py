"""Join absolute-clock restart probes at a saved checkpoint, without fitting."""
import copy
from evaluator.output_validator import read_probe


def read_restart_probe(case,probe,contract,restart):
    checkpoint=restart['checkpoint_time_s']
    before=copy.deepcopy(probe);before['path']=restart['previous_probe_path']
    after=copy.deepcopy(probe);after['path']=restart['resumed_probe_path']
    first=read_probe(case,before,contract);second=read_probe(case,after,contract)
    if first['time_s'][0]!=0 or first['time_s'][-1]<checkpoint:
        raise ValueError('restart_prefix_does_not_cover_checkpoint')
    if second['time_s'][0]<checkpoint:
        raise ValueError('restart_segment_before_checkpoint')
    prefix=[(t,p) for t,p in zip(first['time_s'],first['overpressure_pa']) if t<=checkpoint]
    suffix=[(t,p) for t,p in zip(second['time_s'],second['overpressure_pa']) if t>checkpoint]
    if not prefix or prefix[-1][0]!=checkpoint or not suffix:
        raise ValueError('restart_missing_checkpoint_or_continuation')
    rows=prefix+suffix
    return {**first,'time_s':[x[0] for x in rows],'overpressure_pa':[x[1] for x in rows],
        'restart_lineage':{'checkpoint_time_s':checkpoint,
            'previous_probe_path':before['path'],'resumed_probe_path':after['path'],
            'policy':'Original samples through checkpoint; resumed samples strictly after checkpoint; absolute clock; no fitted shift.'}}
