import pytest
from evaluator.conservation_diagnostics import mass_balance_diagnostic

def test_open_boundary_mass_loss_is_balanced_by_signed_outward_flux():
    r=mass_balance_diagnostic([0.,1.,2.],[10.,9.,8.],[1.,1.,1.])
    assert r['final_balance_residual_kg']==0.
    assert r['exact_RK_stage_balance'] is False and r['scientific_pass'] is None
    assert mass_balance_diagnostic([0.,1.],[10.,11.],[-1.,-1.])['final_balance_residual_kg']==0.

def test_incompatible_time_axes_and_nonfinite_mass_refused():
    for args in (([0.,1.],[10.],[1.,1.]),([0.,0.],[10.,10.],[0.,0.]),([0.,1.],[10.,float('nan')],[0.,0.])):
        with pytest.raises(ValueError):mass_balance_diagnostic(*args)
