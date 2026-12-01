"""Join actual face, stage, caloric and pressure evidence; no model adoption."""
from pathlib import Path
import csv,math,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from tools.round6_thermal_helpers import equal_outputs,transient_energy,readcsv
OUT=ROOT/'references/review/round6';base=ROOT/'references/runs/20261027-transport-r6'
def proof(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)}
native=ROOT/'references/runs/20261027-face-complete-r6/B02-1-early-faceCompleteTrace';upwind=base/'B02-1-early-upwindDiagnostic';original=ROOT/'references/runs/20261027-thermo-r6/B02-1-early-native'
facefile=native/'faceTrace-lambda.csv';faces=readcsv(facefile)
stagefile=native/'activationTrace-cells.csv'
with stagefile.open() as f:stages=list(csv.DictReader(f))
selected=[r for r in faces if r['activation_call']==3 and (r['owner']==3347 or r['neighbour']==3347)]
stages=[r for r in stages if r['call']=='3' and r['cell']=='3347']
theta=readcsv(native/'thermoTrace-cells.csv');first=next(r for r in theta if r['call']==8 and r['cell']==3347)
first['C4_mass_fraction']=first['alpha_c4']*first['rho_c4']/first['rho']
traces={}
for case in (native,upwind):
    summary=readcsv(case/'thermoTrace-summary.csv');energies=transient_energy(case)
    traces[case.name]={'calls':len(summary),'min_T_K':min(r['Tmin'] for r in summary),'max_T_K':max(r['Tmax'] for r in summary),
        'maximum_clamped_cells':max(r['clamped_cells'] for r in summary),'sum_unweighted_corrector_energy_J':math.fsum(r['delta_internal_energy_J'] for r in summary),
        'saved_conserved_energy':energies,'files':[proof(case/'thermoTrace-summary.csv'),proof(case.parent/(case.name+'-build.json')),proof(case.parent/(case.name+'-run.json'))]}
div=next(float(r['div_alphaRhoPhi_lambda']) for r in stages if r['stage']=='after_advection')
reconstructed=math.fsum((r['lambda_mass_flux_kg_s'] if r['owner']==3347 else -r['lambda_mass_flux_kg_s']) for r in selected)/first['cell_volume_m3']
data={'observation_equivalence':equal_outputs(original,native),'same_native_outputs_required':True,
    'mechanism_status':'Native face-to-cell-to-caloric execution chain observed; upstream numerical coupling implicated. No accepted physical-model repair.',
    'target_cell':3347,'actual_face_rows_at_first_failure':selected,'actual_activation_stages_at_first_failure':stages,
    'native_clamp_cell':first,'activation_divergence_from_six_native_faces':reconstructed,'logged_native_divergence':div,
    'face_sum_reproduces_native_divergence':math.isclose(reconstructed,div,rel_tol=1e-13),
    'path':['Riemann convection multiplies the phase mass flux by Kurganov interpolation of lambda.',
        'Kurganov interpolation divides signed wave-speed-weighted lambda by the net mixture volumetric flux. Near cancellation creates a large face lambda even when its two reconstructed values are in[0,1].',
        'In the measured C4-bearing cell, this produces lambda>1 after advection; the native final clamp changes it to1 after the pre-advection reaction rate has already been computed.',
        'The newly activated product EOS requires greater cold energy than the current enthalpy. THE solves a negative mixture temperature; TLow=0 then resets enthalpy.',
        'compressibleBlastSystem::decode immediately writes the corrected enthalpy back into rhoE. The full1.5ms causal control changes pressure peaks materially.'],
    'pre_advection_chemical_rate_is_zero_in_target_cell':all(float(r['ddtLambda_before_advection'])==0 for r in stages),
    'inactive_phase_explanation_rejected_for_measured_cell':first['C4_mass_fraction']>.99,
    'diagnostic_variants':traces,'upwind_scope':'Only five early steps. Upwind changes the activation transport scheme; it neither replaces original Gold nor proves full-window scientific validity, convergence, material calibration or experimental agreement.',
    'original_model_unchanged':True,'TLow_changed':False,'human_approval':'pending','official_gold_added':False,
    'files':[proof(facefile),proof(stagefile),proof(OUT/'native-flux-paths/src/finiteVolume/fluxSchemes/RiemannConvectionScheme/RiemannConvectionScheme.C'),
        proof(OUT/'native-flux-paths/src/finiteVolume/fluxSchemes/fluxSchemes/Kurganov/KurganovFluxScheme.C'),proof(OUT/'C4-thermal-controls.json')]}
dump(OUT/'C4-mechanism.json',data);print('native face divergence reproduced',data['face_sum_reproduces_native_divergence'],'active C4 mass fraction',first['C4_mass_fraction'])
