"""Independent post-state caloric check against the captured native equations.

Only fully reacted C4 cells, original default e0=0, Hf=0 and constant Cv.
This never estimates an unobserved pre-limiter energy correction or certifies EOS.
"""
from pathlib import Path
import math,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
out=ROOT/'references/review/round5/special'
def proof(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)}
def evaluate(values,internal_energy_density):
    rho=values['rho'];a=values['alpha.c4'];rc=values['rho.c4'];ra=values['rho.air'];T=values['T']
    if values['lambda.c4']!=1:raise ValueError('requires_fully_reacted_native_cell')
    massc=a*rc;massair=(1-a)*ra;total=massc+massair
    cold=(609.77e9/4.5*math.exp(-4.5*1601/rc)+12.95e9/1.4*math.exp(-1.4*1601/rc))/1601
    thermal_cv_density=massc*1400+massair*718
    predicted=massc*cold+thermal_cv_density*T
    return {'mass_fraction_C4':massc/total,'native_mixture_Cv_J_kg_K':thermal_cv_density/total,
        'JWL_cold_specific_energy_J_kg_C4':cold,'native_cold_energy_density_J_m3':massc*cold,
        'native_thermal_energy_density_J_m3':thermal_cv_density*T,
        'caloric_prediction_total_internal_energy_density_J_m3':predicted,
        'conserved_state_internal_energy_density_J_m3':internal_energy_density,
        'energy_density_residual_J_m3':internal_energy_density-predicted,
        'relative_residual_against_conserved_internal_energy':(internal_energy_density-predicted)/internal_energy_density if internal_energy_density else None,
        'mixture_density_identity_residual_kg_m3':rho-total,
        'unclipped_temperature_from_conserved_state_and_native_caloric_law_K':(internal_energy_density-massc*cold)/thermal_cv_density}
rows=[]
short=out/'B02-early-thermodynamics.json'
if short.exists():
    for step in load(short).get('saved_steps',[]):
        for cell in step['example_cells']:
            if cell['lambda.c4']!=1:continue
            rows.append({'case':'B02-1-early-transient','time_s':step['time_s'],'cell_index':cell['cell_index'],
                'T_K':cell['T'],**evaluate(cell,cell['internal_energy_density_from_conserved_state_J_m3'])})
for cell in load(ROOT/'references/review/round5/targeted/B10-internal-kinetic-energy.json')['cases']:
    rows.append({'case':cell['case'],'time_s':cell['time_s'],'cell_index':cell['hot_cell_index'],
        'T_K':cell['hot_cell_values']['T'],**evaluate(cell['hot_cell_values'],cell['internal_energy_density_J_m3'])})
files=[proof(ROOT/'references/review/round5/targeted/B10-internal-kinetic-energy.json')]
if short.exists():files.append(proof(short))
files += [proof(ROOT/'references/review/round5/native-model-equations'/name) for name in ('JWLI.H','JWL.C','eConstBlastThermoI.H','eConstBlastThermo.C')]
files.append(proof(ROOT/'references/review/round5/native-sampling-thermo/twoPhaseFluidBlastThermo.C'))
for case in ('references/runs/20261025-thermo-r5-v3/B02-1-early-transient','references/runs/20261022-fixed-b10/B10-1','references/runs/20261022-b10-stability/B10-1-minmod'):
    p=ROOT/case/'constant/phaseProperties'
    if p.exists():files.append(proof(p))
dump(out/'C4-native-caloric-state.json',{'cells':rows,'files':files,'physical_model_validated':False,
    'interpretation':'B02 zero-T post-states can coincide with native JWL cold energy while rhoE remains positive; B10 hot-state e/T can match the native mixed constant-Cv caloric law. This rules out interpreting positive rhoE as positive thermal temperature, but does not measure pre-clamp energy, identify a unique solver defect, validate these EOS outside their range, or authorize clipping/model replacement.'})
print([(r['case'],r['time_s'],r['T_K'],r['relative_residual_against_conserved_internal_energy']) for r in rows[:4]+rows[-2:]])
