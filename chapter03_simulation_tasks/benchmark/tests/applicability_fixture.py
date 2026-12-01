"""Synthetic evidence solely for unit-testing eligible R1/R2 metric paths."""
from evaluator.task_loader import sha256
def qualify(root,reference):
    p=root/'synthetic-experimental-mapping.txt'
    p.write_text('SYNTHETIC UNIT TEST; not experimental evidence or human approval')
    files=[{'path':p.relative_to(root).as_posix(),'sha256':sha256(p)}]
    reference['experimental_applicability']={'condition_id':reference['condition_id'],'sensor_id':reference['sensor_id'],
        **{k:{'status':'verified','definition':'synthetic test mapping','files':files} for k in ('physical_match','sensor_mapping','pressure_basis','time_basis')}}
    return reference
