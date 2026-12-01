import pytest
from evaluator.execution_validator import validate_execution
from helpers import ready_fixture


@pytest.mark.parametrize('mutation,expected',[
 ('missing_end','missing_solver_End'),('short_log','solver_log_time_incomplete'),('fatal','openfoam_fatal'),
 ('timeout','solver_process_failed'),('root','nonroot_execution_unproven'),('nan','nonfinite_solver_log'),
 ('probe_move','unverified_probe_relocation')])
def test_real_evidence_rules_reject_synthetic_counterexamples(tmp_path,mutation,expected):
    root,t,case,evidence,c,g,e=ready_fixture(tmp_path)
    path=evidence/'solver.log';text=path.read_text()
    if mutation=='missing_end':path.write_text(text.replace('End',''))
    if mutation=='short_log':path.write_text('Time = 0.1\nEnd\n')
    if mutation=='fatal':path.write_text(text+'FOAM FATAL ERROR\n')
    if mutation=='timeout':e['commands'][0]['timed_out']=True
    if mutation=='root':e['uid']=0
    if mutation=='nan':path.write_text(text+'rho: nan\n')
    if mutation=='probe_move':path.write_text(text+'blastProbes were not found\n')
    assert expected in validate_execution(case,c,e,evidence)
