"""End-of-step open-boundary diagnostics, explicitly not exact RK budgets."""
import math
from .numerical_metrics import time_axis,vector

def mass_balance_diagnostic(times,masses,outward_fluxes):
    time_axis(times);vector(masses);vector(outward_fluxes)
    if len(times)!=len(masses) or len(times)!=len(outward_fluxes):raise ValueError('mass_flux_time_axis_mismatch')
    if len(times)<2 or masses[0]<=0:raise ValueError('insufficient_mass_balance_observations')
    left=right=0.;history=[]
    for i in range(1,len(times)):
        dt=times[i]-times[i-1]
        left+=dt*outward_fluxes[i-1];right+=dt*outward_fluxes[i]
        trap=(left+right)/2
        history.append({'time_s':times[i],'mass_kg':masses[i],
            'cumulative_outward_mass_kg_trapezoid':trap,
            'balance_residual_kg':masses[i]-masses[0]+trap,
            'relative_residual':(masses[i]-masses[0]+trap)/masses[0]})
    return {'status':'end_of_step_diagnostic','window_s':[times[0],times[-1]],
        'initial_observed_mass_kg':masses[0],'final_observed_mass_kg':masses[-1],
        'end_step_flux_left_integral_kg':left,'end_step_flux_right_integral_kg':right,
        'left_right_quadrature_spread_kg':abs(right-left),
        'final_balance_residual_kg':history[-1]['balance_residual_kg'],
        'maximum_absolute_relative_residual':max(abs(r['relative_residual']) for r in history),
        'history':history,'exact_RK_stage_balance':False,'scientific_pass':None,
        'limitation':'End-of-step flux samples are not the RK-weighted stage fluxes. Left/right spread is a sampling diagnostic, not a rigorous bound on stage error or conservation failure.'}
